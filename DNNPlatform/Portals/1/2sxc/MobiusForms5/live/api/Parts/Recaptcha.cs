using System;
using System.Collections.Generic;
using Newtonsoft.Json;

// Helper to do Recaptcha server-validation
// based on http://stackoverflow.com/questions/27764692/validating-recaptcha-2-no-captcha-recaptcha-in-asp-nets-server-side
// shouldn't really need any modifications, just leave this as is
public class Recaptcha : Custom.Hybrid.Code12
{
  public bool Validate(string encodedResponse)
  {
    // W2-96 (#2642): the score Google returned is kept, so api/FormController.cs can write it into
    // the SystemProtocol line of the submission. It is a MEASUREMENT ONLY: nothing is refused on it.
    Score = null;
    // Log what's happening in case we run into problems
    var wrapLog = Log.Call();

    if(!(encodedResponse is string) || String.IsNullOrEmpty(encodedResponse as string)) 
      throw new Exception("recaptcha is empty");

    // Get the private key from Settings - if it's from presets, it is encrypted
    var secData = GetService<ToSic.Sxc.Services.ISecureDataService>();
    var privateKey = secData.Parse(Settings.GoogleRecaptcha.PrivateKey).Value;

    // Ask google if the verification is valid
    var client = new System.Net.WebClient();
    var GoogleReply = client.DownloadString(string.Format("https://www.google.com/recaptcha/api/siteverify?secret={0}&response={1}", privateKey, encodedResponse));
    var captchaResponse = Convert.Json.To<RecaptchaResponse>(GoogleReply);

    var status = captchaResponse.Success;
    var isSameSite = captchaResponse.Hostname == CmsContext.Site.Url.Replace("https://", "").Split('/')[0];

    if(!status || !isSameSite) {
      Log.Add("recaptcha check failed:" + status);
      throw new Exception("bad recaptcha '" + status + "'" );
    }

    // A v2 key returns no score: the line of protocol then says "recaptcha-score absent".
    Score = captchaResponse.Score;
    Log.Add("recaptcha score: " + (Score.HasValue ? Score.Value.ToString(System.Globalization.CultureInfo.InvariantCulture) : "absent"));

    wrapLog("ok");
    return status && isSameSite;
  }

  // Score of the last call to Validate, or null when the response carried none. Never used to refuse.
  public double? Score { get; private set; }

}


// The response from the Recaptcha Endpoint
public class RecaptchaResponse {
  [JsonProperty("success")]
  public bool Success
  {
    get { return m_Success; }
    set { m_Success = value; }
  }
  private bool m_Success;

  [JsonProperty("error-codes")]
  public List<string> ErrorCodes
  {
    get { return m_ErrorCodes; }
    set { m_ErrorCodes = value; }
  }
  private List<string> m_ErrorCodes;

  [JsonProperty("hostname")]
  public string Hostname
  {
    get { return m_Hostname; }
    set { m_Hostname = value; }
  }
  private string m_Hostname;

  // Present with a reCAPTCHA v3 key only ("score":0.9). A double?: an absent score stays absent,
  // it is never read as 0.0 -- a threshold set on a missing value would refuse real visitors.
  [JsonProperty("score")]
  public double? Score { get; set; }
}