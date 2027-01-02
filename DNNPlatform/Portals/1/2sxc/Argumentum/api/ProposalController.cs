using System.Collections.Generic;
using System.Linq;
using System.Net;
using System.Web.Http;
using DotNetNuke.Web.Api;
using AppCode.Data;
using AppCode.Encyclopedia;

// #2865 - A01-33 : recoit une correction tapee dans la carte et l'enregistre comme une version.
//
// Un visiteur sans compte recoit 401 (DnnAuthorize), un compte sans le role recoit 403. La decision
// est dans AppCode/Encyclopedia/Proposal.cs, que le contrat execute hors du site ; ici ne restent
// que les droits, la lecture et la creation. Aucun Update ni Delete : la fiche n'est jamais touchee.
[DnnAuthorize]
public class ProposalController : Custom.Hybrid.ApiTyped
{
  [HttpPost]
  [ValidateAntiForgeryToken]
  public object Send([FromBody] ProposalInput input)
  {
    if (!ProposalDraft.MayWrite(MyUser.IsContentAdmin, MyUser.Roles.Select(role => role.Name))) {
      throw new HttpResponseException(HttpStatusCode.Forbidden);
    }
    // 2sxc lit les fiches dans la langue de la requete. Si ce n'est pas celle de la page, tout texte
    // semblerait change : on refuse au lieu d'enregistrer une fausse correction.
    if (input == null || EntryPage.NormalizeLanguage(MyContext.Culture.CurrentCode) != input.Lang) {
      return new { refusal = ProposalDraft.RefusedEntry };
    }
    IEnumerable<IEntry> all = input.Kind == "virtue"
      ? App.Data.GetAll<Virtue>().Cast<IEntry>()
      : App.Data.GetAll<Fallacy>().Cast<IEntry>();
    var draft = ProposalDraft.From(input, all);
    if (draft.Refusal != null) { return new { refusal = draft.Refusal }; }
    return new { number = App.Data.Create(draft.ContentType, draft.Values).EntityId };
  }
}
