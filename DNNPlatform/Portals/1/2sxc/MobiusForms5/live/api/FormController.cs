// Add namespaces to enable security in Oqtane & Dnn despite the differences
#if NETCOREAPP
using Microsoft.AspNetCore.Authorization; // .net core [AllowAnonymous] & [Authorize]
using Microsoft.AspNetCore.Mvc;           // .net core [HttpGet] / [HttpPost] etc.
#else
// 2sxclint:disable:no-dnn-namespaces 2sxclint:disable:no-web-namespaces
using System.Web.Http;
#endif
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

[AllowAnonymous]	// define that all commands can be accessed without a login
public class FormController : Custom.Hybrid.Api12
{
  [HttpPost]
  public void ProcessForm([FromBody]Dictionary<string,object> contactFormRequest, string workflowId)
  {
    var wrapLog = Log.Call(useTimer: true);
    // Pre-work: help the dictionary with the values uses case-insensitive key AccessLevel
    contactFormRequest = new Dictionary<string, object>(contactFormRequest, StringComparer.OrdinalIgnoreCase);

    // 0.0. Pre-Check - anti-robot (issue #2642): decide BEFORE any effect, and REFUSE BEFORE the
    // reCAPTCHA check (W2-96). A refused submission never reaches Google: the robot cannot learn
    // anything from the verdict, and a refusal costs no token verification. It is still traced in
    // SystemProtocol under the title "Refus anti-robot (<rule>) <date>", so a visitor refused by
    // mistake stays recoverable (the whole request stays in RawData).
    // The guard MUST NOT touch the configuration: reading Content.Recaptcha on a request the form
    // did not send throws in 2sxc (Entity has no such property), which would turn a refusal into a 500.
    var regleAntiRobot = CreateInstance("Parts/AntiRobot.cs").Verdict(contactFormRequest, AgentUtilisateur(), CmsContext.Module.Id);

    // Refused: add IP / host, timestamp and module, then keep the trace and stop.
    // No entity in the workflow's content-type, no file, no mail, no reCAPTCHA call; the client gets a 400.
    if(regleAntiRobot != null) {
      AjouterContexte(contactFormRequest);
      if(!contactFormRequest.ContainsKey("Title")) {
        contactFormRequest.Add("Title", "Refus anti-robot (" + regleAntiRobot + ") " + DateTime.Now.ToString("s"));
      }
      contactFormRequest.Add("RawData", CreateRawDataEntry(contactFormRequest));
      contactFormRequest.Add("RecaptchaScore", "refuse avant verification");
      Log.Add("anti-robot: submission refused (" + regleAntiRobot + "), before the recaptcha check");
      App.Data.Create("SystemProtocol", contactFormRequest);
      throw new HttpResponseException(System.Net.HttpStatusCode.BadRequest);
    }

    // 0. Pre-Check - validate recaptcha if enabled in the Content object (the form configuration).
    // W2-96: the score returned by Google is kept for the protocol line, it is NOT used to refuse:
    // a threshold chosen without figures would turn away real visitors. Set one when there are figures.
    // null = no verification made (option off); "absent" = verified, the response carried no score (v2 key).
    string scoreRecaptcha = null;
    if(Content.Recaptcha ?? false) {
      Log.Add("checking Recaptcha");
      var recaptcha = CreateInstance("Parts/Recaptcha.cs");
      recaptcha.Validate(contactFormRequest["Recaptcha"] as string);
      var score = recaptcha.Score as double?;
      scoreRecaptcha = score.HasValue ? score.Value.ToString(System.Globalization.CultureInfo.InvariantCulture) : "absent";
    }

    // 0.1. after saving, remove recaptcha fields from the data-package, because we don't want them in the e-mails
    RemoveKeys(contactFormRequest, new string[] { "g-recaptcha-response", "useRecaptcha",  "Recaptcha", "submit" });

    // get configuration for this Form
    var workflow = AsList(App.Data["Workflow"]).Where(w => w.WorkflowId == workflowId).FirstOrDefault();

    // 1. add IP / host, and save all fields
    // if you add fields to your content-type, just make sure they are
    // in the request with the correct name, they will be added automatically
    AjouterContexte(contactFormRequest);
    // add raw-data, in case the content-type has a "RawData" field
    contactFormRequest.Add("RawData", CreateRawDataEntry(contactFormRequest));
    // the score, for the protocol line only (W2-96): never a reason to refuse
    contactFormRequest.Add("RecaptchaScore", scoreRecaptcha ?? "non verifie");
    // add Title (if non given), in case the Content-Type would benefit of an automatic title
    var addTitle = !contactFormRequest.ContainsKey("Title");
    if(addTitle) contactFormRequest.Add("Title", "Form " + DateTime.Now.ToString("s"));

    // Automatically full-save each request into a system-protocol content-type
    // This helps to debug or find submissions in case something wasn't configured right
    Log.Add("Save data to SystemProtocol in case we ever need to see what was submitted");
    App.Data.Create("SystemProtocol", contactFormRequest);

    // Add guid to identify entity after saving (because we need to find it afterwards)
    var guid = Guid.NewGuid();
    contactFormRequest.Add("EntityGuid", guid);
    // W2-96: the score belongs to the protocol line only. ContactSimple has no such attribute:
    // keeping it here would throw on create. Remove it BEFORE the workflow entity is saved.
    contactFormRequest.Remove("RecaptchaScore");
    Log.Add("Save data to content type");
    App.Data.Create(workflow.ContentType, contactFormRequest);

    // Remove Terms and GDPR from the data-package - we don't want them in the e-mails
    RemoveKeys(contactFormRequest, new string[] { "GDPR", "Terms" });

    var files = new List<ToSic.Sxc.Adam.IFile>();

    // Save files to Adam
    if(contactFormRequest.ContainsKey("Files")) {
      Log.Add("Found files, will save");
      foreach(var file in ((Newtonsoft.Json.Linq.JArray)contactFormRequest["Files"]).ToObject<IEnumerable<Dictionary<string, string>>>())
      {
        var data = System.Convert.FromBase64String((file["Encoded"]).Split(',')[1]);
        files.Add(SaveInAdam(stream: new MemoryStream(data), fileName: file["Name"], contentType: workflow.ContentType, guid: guid, field: file["Field"]));
      }

      // Don't keep Files array in ContactFormRequest
      RemoveKeys(contactFormRequest, new string[] { "Files" });
    } else {
      Log.Add("No files found to save");
    }

    CreateInstance("Parts/MailChimp.cs").SubscribeIfEnabled(contactFormRequest);
    // after subscribe, remove mailchimp fields from the data-package because we don't want them in the e-mails
    RemoveKeys(contactFormRequest, new string[] { "MailChimp" });

    // Improve keys / values for nicer presentation in the mail
    // after saving, remove raw-data and the generated title
    // because we don't want them in the e-mails
    RemoveKeys(contactFormRequest, new string[] { "RawData", addTitle ? "Title" : "some-fake-key" });

    // remove App informations from data-package
    // (RecaptchaScore is NOT listed here: it was already removed before App.Data.Create, since
    // ContactSimple has no such attribute. The protocol line kept it; the e-mails never see it.)
    RemoveKeys(contactFormRequest, new string[] { "EntityGuid", "ModuleId",  "SenderIP", "Timestamp" });

    // sending Mails
    var sendMail = CreateInstance("Parts/SendMail.cs");
    sendMail.SendMails(contactFormRequest, workflowId, files);

    wrapLog("ok");
  }

  private dynamic CreateRawDataEntry(Dictionary<string,object> formRequest)
  {
    var data = new Dictionary<string, object>(formRequest, StringComparer.OrdinalIgnoreCase);
    data.Remove("Files");
    return Convert.Json.ToJson(data);
  }

  // Timestamp, SenderIP and ModuleId, added to both paths (refused and admitted) exactly as before.
  // Split out so the refusal can record its trace without reading the form configuration (W2-96).
  private void AjouterContexte(Dictionary<string,object> formRequest)
  {
    formRequest.Add("Timestamp", DateTime.Now);
    // Add the SenderIP in case we need to track down abuse
    #if NETCOREAPP
      formRequest.Add("SenderIP", Request.HttpContext.Connection.RemoteIpAddress?.ToString());
    #else
      formRequest.Add("SenderIP", System.Web.HttpContext.Current.Request.UserHostAddress);
    #endif
    // Add the ModuleId to assign each sent form to a specific module
    formRequest.Add("ModuleId", CmsContext.Module.Id);
  }

  // User-Agent declared by the client (issue #2642)
  private string AgentUtilisateur()
  {
    #if NETCOREAPP
      return Request.HttpContext.Request.Headers["User-Agent"].ToString();
    #else
      return System.Web.HttpContext.Current.Request.UserAgent;
    #endif
  }

  // helpers
  private void RemoveKeys(Dictionary<string,object> contactFormRequest, string[] badKeys)
  {
    foreach (var key in badKeys)
      if(contactFormRequest.ContainsKey(key))
        contactFormRequest.Remove(key);
  }
}
