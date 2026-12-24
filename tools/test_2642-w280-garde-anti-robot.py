#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Banc hors ligne de la garde anti-robot du formulaire de contact (W2-80 puis W2-96, #2642).

Le banc compile TEL QUEL `live/api/Parts/AntiRobot.cs` avec le compilateur C# 5 du cadre
.NET (csc.exe), en lui adjoignant une base `Custom.Hybrid.Code12` vide qui tient lieu de 2sxc,
puis l'exerce au travers de l'enveloppe `AntiRobot.Verdict` -- le meme appel que fait le
controleur (`CreateInstance("Parts/AntiRobot.cs").Verdict(champs, agent, module)`).

DEPUIS W2-96 il compile AUSSI TEL QUEL `live/api/FormController.cs` et `live/api/Parts/Recaptcha.cs`,
sur une base 2sxc factice (configuration, donnees, services, reseau simules) : les deux parcours
(refuse et admis) sont EXECUTES, pas seulement relus. Ce qui est mesure :
- un envoi refuse laisse sa trace SystemProtocol et s'arrete AVANT la verification reCAPTCHA,
  avant la lecture du workflow, avant toute entite du contenu et avant tout courriel ;
- un envoi admis est enregistre comme avant, et sa ligne de protocole porte le score rendu par
  Google (`RecaptchaScore`), sans qu'aucun seuil ne soit applique dessus ;
- un envoi admis sans score (clef v2) porte « absent », et jamais 0.
Un serveur Google factice repond ce que le cas demande ; aucune clef n'est lue ni fabriquee.

Il lit aussi le texte du controleur et des gabarits : le champ leurre porte le meme nom dans
le gabarit et dans la regle, le controleur appelle la garde, et refuse avant la verification
reCAPTCHA, apres la trace du protocole et avant l'enregistrement du contenu.

Chaque verification est jouee sur le texte sain (doit etre VERTE), puis sur une version mutee
de la ligne qu'elle regarde (doit etre ROUGE) : un mutant qui survit accuse le banc, pas la garde.

Les fixtures sont synthetiques -- ou, pour les rafales observees, des chaines aleatoires REGENEREES
dans la meme forme (mesures : longueur, majuscules interieures, suite de consonnes) : les valeurs
reelles ne sont pas recopiees, et aucune adresse recue n'apparait. Les envois reels de la base
servie ne passent PAS ici : ils ne sont joues que sur le siege, en lecture seule, par
l'option `--corpus <fichier>` ; seuls les comptages sont publies.

Sans csc.exe (machine autre que Windows) : sortie 3, « non applicable ».

    python -I tools/test_2642-w280-garde-anti-robot.py [--corpus <fichier de cas>]

Format du fichier de cas (une ligne par cas, champs separes par une tabulation, chaque valeur
en base 64 UTF-8 ; un champ ABSENT s'ecrit `-`) :
    id attendu sujet message nom courriel leurre agent
`attendu` vaut `-` (admis) ou le nom de la regle qui doit refuser.
"""
import base64
import hashlib
import os
import pathlib
import re
import subprocess
import sys

ICI = pathlib.Path(__file__).resolve().parent
RACINE = ICI.parent
APP = RACINE / "DNNPlatform" / "Portals" / "1" / "2sxc" / "MobiusForms5" / "live"
FICHIERS = {
    "garde": APP / "api" / "Parts" / "AntiRobot.cs",
    "controleur": APP / "api" / "FormController.cs",
    "recaptcha": APP / "api" / "Parts" / "Recaptcha.cs",
    "gabarit": APP / "shared" / "_PotDeMiel.cshtml",
    "formulaire": APP / "_Contact Form.cshtml",
}
MODULE = 600
PRIORITE = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
CSC = pathlib.Path(os.environ.get("W280_CSC", r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"))
SORTIE_DEFAUT = RACINE / ".tmp" / "w280-banc"

BASE_2SXC = """namespace Custom { namespace Hybrid { public class Code12 { } } }
"""

# Execution du controleur et du reCAPTCHA TELS QUELS : tout ce que le controleur attend de 2sxc
# (configuration, donnees, services, journal, courriel, reseau) est factice et COMPTE ses appels.
# Le harnais lit des cas : id, mode (recaptcha on/off), reponse de Google, jeton, agent, champs.
# Pour chaque cas il imprime les effets observes -- jamais les valeurs saisies.
HARNAIS_CONTROLEUR = r"""using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Mail;
using System.Text;
using System.Web;
using System.Web.Http;

namespace System.Web {
  public class HttpContext {
    public static HttpContext Current = new HttpContext();
    public HttpRequest Request = new HttpRequest();
  }
  public class HttpRequest {
    public string UserHostAddress = "203.0.113.9";
    public string UserAgent;
  }
}
namespace System.Web.Http {
  public class AllowAnonymousAttribute : Attribute { }
  public class HttpPostAttribute : Attribute { }
  public class FromBodyAttribute : Attribute { }
  public class HttpResponseException : Exception {
    public HttpStatusCode StatusCode;
    public HttpResponseException(HttpStatusCode c) { StatusCode = c; }
  }
}
namespace ToSic.Sxc.Adam { public interface IFile { } }
namespace ToSic.Sxc.Services {
  public interface ISecureDataService { DonneeSecrete Parse(object valeur); }
  public interface IMailService { void Send(string from, string to, string cc, string replyTo, string subject, string body, object attachments); }
  public interface ISystemLogService { void Add(string source, string message); }
}
public class DonneeSecrete {
  public object Value = "clef-factice-du-banc";
  public bool IsSecuredBy(string s) { return false; }
}
public class JetonSecurise : DonneeSecrete {
  public string PrivateKey = "clef-factice-du-banc";
}
public class ReglagesFaux {
  public JetonSecurise GoogleRecaptcha = new JetonSecurise();
}
public class JournalFaux {
  public List<string> Lignes = new List<string>();
  public void Add(string m) { Lignes.Add(m); }
  // Le controleur ET le reCAPTCHA font `Log.Call(useTimer: true)` / `Log.Call()` et appellent le
  // delegue rendu : wrapLog("ok"). Une methode, donc ; un champ Func ne lierait pas le nom.
  public Action<string> Call() { return Call(false); }
  public Action<string> Call(bool useTimer) { return delegate(string m) { Lignes.Add("call:" + m); }; }
}

// Stubs minimaux de Newtonsoft.Json : Recaptcha.cs porte des attributs [JsonProperty], et le
// controleur caste contactFormRequest["Files"] en JArray. Aucun JSON reel n'est analyse ici :
// Convert.Json.To<T> (ci-dessous) lit la reponse factice ecrite par le cas.
namespace Newtonsoft.Json {
  public class JsonPropertyAttribute : Attribute { public JsonPropertyAttribute(string nom) { } }
}
namespace Newtonsoft.Json.Linq {
  public class JArray {
    private List<Dictionary<string, string>> _elements = new List<Dictionary<string, string>>();
    public JArray Add(Dictionary<string, string> e) { _elements.Add(e); return this; }
    public T ToObject<T>() { return (T)(object)_elements; }
  }
}

// Enregistrements factices. App.Data.Create(type, champs) est une VRAIE methode : Data est type
// statiquement, donc `App.Data["Workflow"]` a un type statique et la lambda du Where du controleur
// se lie (CS1977 si Data etait dynamic). Create reproduit App.Data.Create de 2sxc : memoriser par
// type, en copiant les champs. Chaque enregistrement est relisible par le banc, jamais affiche.
public class DonneesFaux {
  public Dictionary<string, List<Dictionary<string, object>>> Enregistres = new Dictionary<string, List<Dictionary<string, object>>>();
  public IEnumerable<object> this[string type] { get { Banc.LectureWorkflow++; return new List<object> { Banc.Workflow }; } }
  // Les attributs REELS du type servi, mesures le 24/12 sur l'instance de production
  // (SystemProtocol, ContentTypeId 315) : Title, RawData, Technical, Timestamp, SenderIP,
  // ModuleId. 2sxc 22.01 IGNORE les cles que le type ne porte pas : le controleur SERVI passe
  // deja Subject, Message, SenderName, SenderMail et MailChimp -- qui ne sont pas des attributs --
  // et les lignes de protocole s'ecrivent quand meme. Le factice le reproduit, sinon il laisse
  // croire qu'une cle racine se persiste : c'est precisement ce qui a fait passer le P2 du
  // 23/12 (contre-revue po-2024). Les types non mesures (ContactSimple) restent permissifs.
  public static readonly Dictionary<string, string[]> AttributsParType = new Dictionary<string, string[]> {
    { "SystemProtocol", new string[] { "Title", "RawData", "Technical", "Timestamp", "SenderIP", "ModuleId" } },
  };
  public void Create(string type, Dictionary<string, object> champs) {
    var copie = new Dictionary<string, object>(champs, StringComparer.OrdinalIgnoreCase);
    if (AttributsParType.ContainsKey(type)) {
      var connus = AttributsParType[type];
      var gardes = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
      foreach (var kv in copie) if (Array.IndexOf(connus, kv.Key) >= 0) gardes[kv.Key] = kv.Value;
      Banc.ClefsIgnorees += copie.Count - gardes.Count;
      copie = gardes;
    }
    if (!Enregistres.ContainsKey(type)) Enregistres[type] = new List<Dictionary<string, object>>();
    Enregistres[type].Add(copie);
  }
}
public class CourrielsFaux : ToSic.Sxc.Services.IMailService {
  public void Send(string from, string to, string cc, string replyTo, string subject, string body, object attachments) {
    Banc.Courriels++;
  }
}
public class SecuriseFaux : ToSic.Sxc.Services.ISecureDataService {
  public DonneeSecrete Parse(object valeur) { return new DonneeSecrete(); }
}
public class SystemLogFaux : ToSic.Sxc.Services.ISystemLogService {
  public void Add(string source, string message) { }
}

public static class Banc {
  public static int LectureWorkflow = 0;
  public static int Courriels = 0;
  public static int AppelsGoogle = 0;
  public static int AppelsMailChimp = 0;
  public static List<string> ChampsDuCourriel = new List<string>();
  // Nombre de cles ecartees parce que le type cible ne les porte pas (2sxc 22.01 les ignore).
  public static int ClefsIgnorees = 0;
  public static string ReponseGoogle = "{\"success\":true,\"hostname\":\"exemple.org\"}";
  public static bool? RecaptchaActif = true;
  public static DonneesFaux Donnees = new DonneesFaux();
  public static dynamic Workflow = new WorkflowFaux();
  // actif : "1" = declaree active ; "0" = declaree inactive ; "x" = NON declaree (lire leve).
  public static void Reinit(string reponse, string actif) {
    LectureWorkflow = 0; Courriels = 0; AppelsGoogle = 0; AppelsMailChimp = 0;
    ChampsDuCourriel = new List<string>();
    ClefsIgnorees = 0;
    ReponseGoogle = reponse;
    RecaptchaActif = actif == "x" ? (bool?)null : (actif == "1");
    Donnees = new DonneesFaux(); Workflow = new WorkflowFaux();
  }
}
public class WorkflowFaux {
  public string WorkflowId = "ContactDefault";
  public string ContentType = "ContactSimple";
}
// Configuration du formulaire. En 2sxc, lire une propriete que le type de contenu ne declare pas
// LEVE (« Entity has no such property »). Ici : RecaptchaActif=false signifie que la configuration
// NE DECLARE PAS Recaptcha -- la lire leve. C'est exactement ce qui rend dangereux un refus qui
// lirait la configuration : sur un envoi refuse, le moindre Content.Recaptcha devant le verdict
// transformerait le refus en 500. Les cas refuses SANS jeton le prouvent : si le refus lisait la
// configuration, ils mourraient en EXC au lieu de 400.
public class ConfigFaux {
  public object Recaptcha {
    get {
      if (Banc.RecaptchaActif == null) throw new Exception("Entity has no such property: Recaptcha");
      return (object)Banc.RecaptchaActif.Value;
    }
  }
}
public class ModuleFaux { public int Id = 600; }
public class SiteFaux { public string Url = "https://exemple.org/"; }
public class ContexteFaux { public ModuleFaux Module = new ModuleFaux(); public SiteFaux Site = new SiteFaux(); }

namespace Custom { namespace Hybrid {
  public class Code12 {
    public dynamic Content = new ConfigFaux();
    public dynamic Settings = new ReglagesFaux();
    public JournalFaux Log = new JournalFaux();
    public ContexteFaux CmsContext = new ContexteFaux();
    // App ET Data sont types statiquement : `App.Data["Workflow"]` a un type statique, AsList(...)
    // n'est pas dynamique et la lambda du Where se lie. Content reste dynamic, comme chez 2sxc :
    // `Content.Recaptcha ?? false` est un ?? sur une valeur dynamique, resolu a l'execution.
    public AppFaux App = new AppFaux();
    public dynamic CreateInstance(string chemin) {
      if (chemin.EndsWith("AntiRobot.cs")) return new AntiRobot();
      if (chemin.EndsWith("Recaptcha.cs")) return new Recaptcha();
      if (chemin.EndsWith("SendMail.cs")) return new SendMailFaux();
      if (chemin.EndsWith("MailChimp.cs")) return new MailChimpFaux();
      throw new Exception("CreateInstance inattendu : " + chemin);
    }
    public T GetService<T>() {
      if (typeof(T) == typeof(ToSic.Sxc.Services.ISecureDataService)) return (T)(object)new SecuriseFaux();
      throw new Exception("GetService inattendu : " + typeof(T).Name);
    }
  }
  public class Api12 : Code12 {
    public IEnumerable<dynamic> AsList(IEnumerable<object> data) { return data.Select(x => (dynamic)x); }
    public ToSic.Sxc.Adam.IFile SaveInAdam(Stream stream, string fileName, string contentType, Guid guid, string field) { return null; }
  }
  public class SendMailFaux {
    public void SendMails(Dictionary<string, object> champs, string workflowId, object files) {
      Banc.Courriels++;
      // Ce qui part dans le courriel ne doit JAMAIS porter le score, l'IP, le module ni le titre genere.
      Banc.ChampsDuCourriel = new List<string>(champs.Keys);
    }
  }
  public class MailChimpFaux {
    public void SubscribeIfEnabled(Dictionary<string, object> champs) { Banc.AppelsMailChimp++; }
  }
  public class AppFaux { public DonneesFaux Data { get { return Banc.Donnees; } } }
}}

// Convert.Json est appele SANS prefixe par FormController.cs et Recaptcha.cs. Ces fichiers sont
// SANS namespace : un `Convert` GLOBAL est donc trouve AVANT System.Convert (la portee englobante
// l'emporte sur using System). Le stub est donc global, et JAMAIS dans System : y redefinir Convert
// provoquerait CS0433 contre le System.Convert du cadre. Les fichiers reels gardent leur
// System.Convert (Base64 des pieces jointes) ; le harnais, lui, ecrit global::System.Convert partout.
// Aucun analyseur JSON : Convert.Json.To<T> lit la reponse factice ecrite par le cas, et c'est bien
// Recaptcha.cs TEL QUEL qui en extrait le score.
public static class Convert {
  public static string ToString(object o) { return global::System.Convert.ToString(o); }
  public static class Json {
    // Serialisation fidele pour le banc : le RawData doit PORTER le score, pour qu'il soit lu
    // la ou il se trouve reellement -- dans l'attribut RawData, pas dans une cle racine que le
    // type servi ignore (2sxc 22.01). Aucun analyseur JSON n'est necessaire : le banc lit une
    // forme simple, et les valeurs ne sont jamais relues.
    public static string ToJson(object o) {
      var d = o as IDictionary<string, object>;
      if (d == null) return "json-factice";
      var morceaux = new List<string>();
      foreach (var kv in d) {
        var valeur = global::System.Convert.ToString(kv.Value) ?? "";
        morceaux.Add("\"" + kv.Key + "\":\"" + valeur.Replace("\\", "\\\\").Replace("\"", "\\\"") + "\"");
      }
      return "{" + string.Join(",", morceaux.ToArray()) + "}";
    }
    public static T To<T>(string texte) {
      var reponse = new RecaptchaResponse();
      foreach (var morceau in texte.Trim().Trim('{', '}').Split(',')) {
        var kv = morceau.Split(':');
        if (kv.Length != 2) continue;
        var cle = kv[0].Trim().Trim('"'); var val = kv[1].Trim().Trim('"');
        if (cle == "success") reponse.Success = val == "true";
        else if (cle == "hostname") reponse.Hostname = val;
        else if (cle == "score") reponse.Score = double.Parse(val, System.Globalization.CultureInfo.InvariantCulture);
      }
      return (T)(object)reponse;
    }
  }
}

public static class HarnaisControleur {
  private static string Decoder(string b64) {
    return b64 == "-" ? null : Encoding.UTF8.GetString(System.Convert.FromBase64String(b64));
  }
  public static int Main(string[] args) {
    Console.OutputEncoding = new UTF8Encoding(false);
    var lignes = File.ReadAllLines(args[0], Encoding.UTF8);
    foreach (var ligne in lignes) {
      if (ligne.Length == 0) continue;
      var f = ligne.Split('\t');
      // id | recaptcha(1=actif, 0=declare inactif, x=non declare) | reponseGoogle | jetonRecaptcha
      //    | agent | sujet | message | nom | courriel | leurre
      Banc.Reinit(Decoder(f[2]), f[1]);
      var champs = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
      string[] cles = { "Subject", "Message", "SenderName", "SenderMail" };
      for (var i = 5; i < 9; i++) {
        var v = Decoder(f[i]);
        if (v != null) champs.Add(cles[i - 5], v);
      }
      var leurre = Decoder(f[9]);
      if (leurre != null) champs.Add("Website-600", leurre);
      var jeton = Decoder(f[3]);
      if (jeton != null) champs.Add("Recaptcha", jeton);
      // Champs supplementaires envoyes par le client : paires cle/valeur apres les dix champs du
      // cas. Ils servent a envoyer une cle RESERVEE (Title, Timestamp, SenderIP, ModuleId,
      // RawData...) et a prouver que le controleur l'ecrase au lieu de lever. Valeurs jamais affichees.
      for (var i = 10; i + 1 < f.Length; i += 2) champs[f[i]] = Decoder(f[i + 1]);
      System.Web.HttpContext.Current.Request.UserAgent = Decoder(f[4]);
      var controleur = new FormController();
      string statut;
      try {
        controleur.ProcessForm(champs, "ContactDefault");
        statut = "204";
      } catch (System.Web.Http.HttpResponseException e) {
        statut = ((int)e.StatusCode).ToString();
      } catch (Exception e) {
        statut = "EXC:" + e.GetType().Name + ":" + e.Message;
      }
      var protocoles = Banc.Donnees.Enregistres.ContainsKey("SystemProtocol") ? Banc.Donnees.Enregistres["SystemProtocol"] : new List<Dictionary<string, object>>();
      var contacts = Banc.Donnees.Enregistres.ContainsKey("ContactSimple") ? Banc.Donnees.Enregistres["ContactSimple"] : new List<Dictionary<string, object>>();
      string titre = "-", score = "-", moduleProtocole = "-", titreContact = "-", clesProtocole = "-";
      if (protocoles.Count > 0) {
        var p = protocoles[0];
        var t = p.ContainsKey("Title") ? System.Convert.ToString(p["Title"]) : "";
        // On ne sort JAMAIS une valeur saisie : seulement la nature du titre et sa regle.
        titre = t.StartsWith("Refus anti-robot") ? t.Substring(0, Math.Min(t.IndexOf(')') >= 0 ? t.IndexOf(')') + 1 : 40, t.Length))
              : (t.StartsWith("Form ") ? "Form <date>" : (p.ContainsKey("Title") ? "AUTRE" : "ABSENT"));
        // Le score est note dans le RawData : le type servi ne porte pas d'attribut
        // RecaptchaScore (mesure du 24/12 sur l'instance de production) et 2sxc ignore la cle
        // racine. On le lit donc la ou il se trouve reellement.
        score = "ABSENT";
        if (p.ContainsKey("RawData")) {
          var brut = System.Convert.ToString(p["RawData"]) ?? "";
          var trouve = System.Text.RegularExpressions.Regex.Match(brut, "\"RecaptchaScore\":\"([^\"]*)\"");
          if (trouve.Success) score = trouve.Groups[1].Value;
        }
        moduleProtocole = p.ContainsKey("ModuleId") && p.ContainsKey("SenderIP") && p.ContainsKey("Timestamp") ? "oui" : "non";
        // Les attributs de la ligne de protocole TELLE QUE 2sxc la garde : des noms de cles, jamais
        // de valeurs. Attendu : les attributs du type servi, et PAS RecaptchaScore (qui voyage dans
        // RawData). C'est la preuve d'execution que le score atteint la ligne.
        var nomsCles = new List<string>(p.Keys);
        nomsCles.Sort(StringComparer.Ordinal);
        clesProtocole = string.Join(";", nomsCles.ToArray());
      }
      if (contacts.Count > 0) {
        titreContact = contacts[0].ContainsKey("Title") ? "oui" : "non";
      }
      string interditsDansCourriel = "-";
      if (Banc.Courriels > 0) {
        string[] interdits = { "RecaptchaScore", "SenderIP", "ModuleId", "Timestamp", "RawData", "EntityGuid", "Recaptcha", "g-recaptcha-response", "Website-600", "GDPR", "Terms", "MailChimp" };
        var presents = new List<string>();
        foreach (var k in interdits) if (Banc.ChampsDuCourriel.Contains(k)) presents.Add(k);
        interditsDansCourriel = presents.Count == 0 ? "aucun" : string.Join(",", presents.ToArray());
      }
      Console.WriteLine(string.Join("\t", new string[] {
        f[0], statut,
        "protocoles=" + protocoles.Count,
        "contacts=" + contacts.Count,
        "courriels=" + Banc.Courriels,
        "google=" + Banc.AppelsGoogle,
        "mailchimp=" + Banc.AppelsMailChimp,
        "workflow_lu=" + (Banc.LectureWorkflow > 0 ? 1 : 0),
        "titre=" + titre,
        "score=" + score,
        "contexte=" + moduleProtocole,
        "contact_titre=" + titreContact,
        "contact_score=" + (contacts.Count > 0 && contacts[0].ContainsKey("RecaptchaScore") ? 1 : 0),
        "contact_rawdata=" + (contacts.Count > 0 && contacts[0].ContainsKey("RawData") ? 1 : 0),
        "courriel_interdits=" + interditsDansCourriel,
        "cles_protocole=" + clesProtocole,
        "cles_ignorees=" + Banc.ClefsIgnorees,
      }));
    }
    return 0;
  }
}
"""

# Le comptage des appels a Google se fait dans le WebClient factice, declare avant Recaptcha.cs.
WEBCLIENT_FACTICE = r"""namespace System.Net {
  public class WebClient {
    public string DownloadString(string adresse) {
      Banc.AppelsGoogle++;
      return Banc.ReponseGoogle;
    }
  }
}
"""

HARNAIS = """using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

public static class Harnais
{
  private static string Decoder(string b64)
  {
    return b64 == "-" ? null : Encoding.UTF8.GetString(Convert.FromBase64String(b64));
  }

  public static int Main(string[] args)
  {
    Console.OutputEncoding = new UTF8Encoding(false);
    var lignes = File.ReadAllLines(args[0], Encoding.UTF8);
    foreach (var ligne in lignes)
    {
      if (ligne.Length == 0) continue;
      var f = ligne.Split('\\t');
      var champs = new Dictionary<string, object>();
      string[] cles = { "Subject", "Message", "SenderName", "SenderMail" };
      for (var i = 2; i < 6; i++)
      {
        var v = Decoder(f[i]);
        if (v != null) champs.Add(cles[i - 2], v);
      }
      var leurre = Decoder(f[6]);
      if (leurre != null) champs.Add("Website-" + args[1], leurre);
      var verdict = new AntiRobot().Verdict(champs, Decoder(f[7]), int.Parse(args[1]));
      Console.WriteLine(f[0] + "\\t" + (verdict ?? "-"));
    }
    return 0;
  }
}
"""

AGENT_NAVIGATEUR = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36")
# Agent de l'outil du 19/12/2026 : celui d'un navigateur, envoye ENTRE GUILLEMETS (journal IIS ;
# temoin du 19/12 08:22Z : un agent envoye entre guillemets est journalise entre guillemets).
AGENT_ENTRE_GUILLEMETS = ('"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"')

import random


def _jeton_aleatoire(graine, longueur, suite_visee, majuscules_visees):
    """Une chaine au hasard DANS LA FORME observee, jamais la chaine recue : les rafales du 01/12,
    du 19/12 et du 23/12/2026 sont decrites par leurs mesures (longueur, plus longue suite de
    consonnes, majuscules interieures), et le generateur n'accepte une chaine que si elle reproduit
    ces mesures. Deterministe : la graine est fixee, le banc est rejouable."""
    voyelles = "aeiouyAEIOUY"
    hasard = random.Random(graine)
    for _ in range(20000):
        lettres = [hasard.choice("bcdfghjklmnpqrstvwxz") for _ in range(suite_visee)]
        reste = [hasard.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(longueur - suite_visee)]
        mot = reste + lettres
        hasard.shuffle(mot)
        mot = "".join(mot)
        mot = mot[0].lower() + mot[1:]
        # des majuscules interieures, au hasard, exactement le nombre demande
        positions = hasard.sample(range(1, longueur), majuscules_visees)
        mot = "".join(c.upper() if i in positions else c for i, c in enumerate(mot))
        if _mesures_jeton(mot) == (longueur, majuscules_visees, suite_visee):
            return mot
    raise AssertionError("generation impossible pour %r" % ((longueur, suite_visee, majuscules_visees),))


def _mesures_jeton(texte):
    """(longueur, majuscules interieures, plus longue suite de consonnes) -- les memes definitions
    que AntiRobotRegles.EstJetonAleatoire, pour que la fixture porte la forme visee."""
    voyelles = "aeiouyAEIOUY"
    suite = suite_max = maj = 0
    for position, c in enumerate(texte):
        if "A" <= c <= "Z" and position > 0:
            maj += 1
        suite = 0 if c in voyelles else suite + 1
        suite_max = max(suite_max, suite)
    return (len(texte), maj, suite_max)


# Mesures des rafales, relevees dans la base servie (lecture seule ; fiche, section « Les rafales »).
# 19/12 : sujet 20 lettres / 9 majuscules interieures / suite 8 ; message 17 / 7 / 5 ; nom 19 / 8 / 5.
# 23/12 10:29Z : sujet 23 / 11 / 12 ; message 16 / 8 / 4 (sous le seuil) ; nom 23 / 13 / 5.
RAFALE_19 = dict(sujet=_jeton_aleatoire(1912, 20, 8, 9),
                 message=_jeton_aleatoire(1913, 17, 5, 7),
                 nom=_jeton_aleatoire(1914, 19, 5, 8))
# 01/12 : la garde du message seul suffisait deja ; on garde une forme de la meme famille.
RAFALE_01 = dict(sujet=_jeton_aleatoire(112, 22, 9, 9),
                 message=_jeton_aleatoire(113, 19, 6, 8),
                 nom=None)
COURRIEL = "quelconque@example.com"
BONJOUR = "Bonjour, je souhaite commander deux jeux."
JETON = "champ-sans-langue"

# (id, attendu, sujet, message, nom, courriel, leurre, agent) -- attendu = regle qui refuse, ou None
CAS = [
    # --- les rafales observees, regenerees dans leur forme (champ leurre absent) ---
    ("rafale-19-1", JETON, RAFALE_19["sujet"], RAFALE_19["message"], RAFALE_19["nom"], COURRIEL, None, AGENT_ENTRE_GUILLEMETS),
    ("rafale-19-2", JETON, RAFALE_19["sujet"], "  " + RAFALE_19["message"] + " \n", RAFALE_19["nom"], COURRIEL, None, AGENT_NAVIGATEUR),
    ("rafale-01-1", JETON, RAFALE_01["sujet"], RAFALE_01["message"], RAFALE_01["nom"], COURRIEL, None, None),
    ("rafale-01-2", JETON, RAFALE_01["sujet"], RAFALE_01["message"], RAFALE_01["nom"], COURRIEL, None, ""),
    # --- W2-96 : la forme du 23/12. Le message seul ne declenche PAS (suite de 4, seuil 5 inchange).
    # C'est le sujet ou le nom qui refuse. Le seuil du message n'est PAS baisse : c'est lui qui
    # protege les vrais mots. Ces trois cas meurent si l'on retire le sujet ou le nom de la regle.
    ("r23-message-suite-4-seul-le-nom", JETON,
     "Question sur le jeu", _jeton_aleatoire(2301, 16, 4, 8), _jeton_aleatoire(2302, 23, 5, 13),
     COURRIEL, None, AGENT_NAVIGATEUR),
    ("r23-message-suite-4-seul-le-sujet", JETON,
     _jeton_aleatoire(2303, 23, 12, 11), _jeton_aleatoire(2304, 16, 4, 8), "Marie Durand",
     COURRIEL, None, AGENT_NAVIGATEUR),
    ("r23-message-suite-4-sujet-et-nom", JETON,
     _jeton_aleatoire(2305, 23, 12, 11), _jeton_aleatoire(2306, 16, 4, 8), _jeton_aleatoire(2307, 23, 5, 13),
     COURRIEL, None, AGENT_NAVIGATEUR),
    # la meme forme, sujet et nom NETTOYES : le message a suite de 4 doit rester admis.
    # C'est ce cas qui empeche de « reparer » le 23/12 en baissant le seuil du message a 4.
    ("r23-message-suite-4-sujet-nom-propres", None,
     "Commande de deux jeux", _jeton_aleatoire(2308, 16, 4, 8), "Marie Durand",
     COURRIEL, None, AGENT_NAVIGATEUR),
    # le nom seul, avec un message en langue courante : refuse, et rien d'autre ne le refuse
    ("nom-seul-aleatoire", JETON, "Commande de deux jeux", BONJOUR, _jeton_aleatoire(2309, 19, 11, 7),
     COURRIEL, None, AGENT_NAVIGATEUR),
    ("sujet-seul-aleatoire", JETON, _jeton_aleatoire(2310, 21, 10, 12), BONJOUR, "Marie Durand",
     COURRIEL, None, AGENT_NAVIGATEUR),
    # Le jeton est MESURE apres Trim() : un blanc avant ou apres ne le sauve pas. Ces trois cas
    # tuent le mutant « message-non-tronque » (t = texte au lieu de texte.Trim()) : sans Trim, le
    # blanc fait sortir la boucle au premier caractere non lettre et le jeton serait admis.
    ("jeton-blanc-devant-message", JETON, "Commande", " \t" + RAFALE_19["message"], "Marie Durand",
     COURRIEL, None, AGENT_NAVIGATEUR),
    ("jeton-blanc-devant-nom", JETON, "Commande", BONJOUR, "\n " + _jeton_aleatoire(2311, 19, 11, 7),
     COURRIEL, None, AGENT_NAVIGATEUR),
    ("jeton-blanc-devant-sujet", JETON, "  " + _jeton_aleatoire(2312, 21, 10, 12), BONJOUR, "Marie Durand",
     COURRIEL, None, AGENT_NAVIGATEUR),
    # A l'inverse, un blanc INTERIEUR reste un signe de langue : le champ echappe a la regle.
    ("jeton-blanc-interieur-nom", None, "Commande", BONJOUR,
     _jeton_aleatoire(2313, 19, 11, 7) + " " + _jeton_aleatoire(2314, 19, 11, 7),
     COURRIEL, None, AGENT_NAVIGATEUR),
    # --- regle du champ leurre : rempli = refuse, quelle que soit la teneur du message ---
    ("leurre-rempli", "pot-de-miel", "Commande", BONJOUR, "Marie Durand", COURRIEL, "http://exemple.org/", AGENT_NAVIGATEUR),
    ("leurre-et-jeton", "pot-de-miel", RAFALE_19["sujet"], RAFALE_19["message"], RAFALE_19["nom"], COURRIEL, RAFALE_19["sujet"], AGENT_ENTRE_GUILLEMETS),
    ("leurre-espaces", None, "Commande", BONJOUR, "Marie Durand", COURRIEL, "   ", AGENT_NAVIGATEUR),
    ("leurre-vide", None, "Commande", BONJOUR, "Marie Durand", COURRIEL, "", AGENT_NAVIGATEUR),
    # --- regle de l'agent : un guillemet = refuse ; agent absent ou vide = admis ---
    ("agent-guillemets", "agent-utilisateur", "Commande", BONJOUR, "Marie Durand", COURRIEL, None, AGENT_ENTRE_GUILLEMETS),
    ("agent-guillemet-interieur", "agent-utilisateur", "Commande", BONJOUR, "Marie Durand", COURRIEL, None, 'Mozilla/5.0 (Windows NT 10.0) "x" Chrome/148.0.0.0'),
    ("agent-absent", None, "Commande", BONJOUR, "Marie Durand", COURRIEL, None, None),
    ("agent-vide", None, "Commande", BONJOUR, "Marie Durand", COURRIEL, None, ""),
    # --- frontieres de la regle du jeton : longueur, majuscules interieures, suite de consonnes ---
    ("jeton-12-lettres-suite-6", JETON, "Question", "aBCDFGhijKlM", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("jeton-12-lettres-suite-3", None, "Question", "aBcdeFghijKl", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("jeton-11-lettres-suite-6", None, "Question", "aBCDFGhijKl", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("un-espace-suffit", None, "Question", RAFALE_19["message"] + " " + RAFALE_19["sujet"], "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("un-chiffre-suffit", None, "Question", RAFALE_19["message"] + "7", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("un-accent-suffit", None, "Remerciements", "Félicitations", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("majuscules-seules", None, "Remerciements", "FELICITATIONS", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("minuscules-seules", None, "Remerciements", "concatenation", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("minuscules-suite-7", None, "Remerciements", "angstschreeuw", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("initiale-seule-suite-7", None, "Remerciements", "Angstschreeuw", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    # un mot compose garde une suite de 5 consonnes ("Entschuldigung") : les majuscules interieures le protegent
    ("suite-5-une-majuscule-interieure", None, "Gruss", "VerspaetungEntschuldigung", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("suite-5-deux-majuscules-interieures", None, "Gruss", "EntschuldigungBitteHeute", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("trois-majuscules-suite-3", None, "Danke", "DankeSchonFurAlles", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("trois-majuscules-suite-4", None, "Streng", "StrengVertraulichNichtWeitersagen", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("mot-compose-casse", None, "Remerciements", "MerciBeaucoupPourTout", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("mot-compose-casse-2", None, "Gruss", "HerzlichWillkommen", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    # --- envois humains, huit langues et formes courtes : tous admis ---
    ("fr", None, "Jeu Argumentum", "Bonjour,\nEst-il encore possible de commander le jeu ?\nMerci d'avance,\nMarie", "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("en", None, "Order", "Hello,\nI would like to buy two copies of the game. Is it still available?\nThanks!", "John Smith", COURRIEL, None, AGENT_NAVIGATEUR),
    ("de", None, "Bestellung", "Guten Tag,\nkönnen Sie das Spiel noch liefern? Vielen Dank und schöne Grüße", "Anna Müller", COURRIEL, None, AGENT_NAVIGATEUR),
    ("es", None, "Pedido", "Hola,\n¿Sigue disponible el juego? Muchas gracias.", "Ana García", COURRIEL, None, AGENT_NAVIGATEUR),
    ("pt", None, "Encomenda", "Olá,\ngostaria de saber se o jogo ainda está disponível. Obrigado.", "João Silva", COURRIEL, None, AGENT_NAVIGATEUR),
    ("ru", None, "Заказ", "Здравствуйте!\nПодскажите, пожалуйста, можно ли ещё заказать игру? Спасибо.", "Иван Иванов", COURRIEL, None, AGENT_NAVIGATEUR),
    ("ar", None, "طلب", "مرحباً، هل ما زالت اللعبة متاحة للطلب؟ شكراً لكم.", "محمد علي", COURRIEL, None, AGENT_NAVIGATEUR),
    ("fa", None, "سفارش", "سلام، آیا بازی هنوز برای سفارش در دسترس است؟ متشکرم.", "رضا محمدی", COURRIEL, None, AGENT_NAVIGATEUR),
    ("zh", None, "订单", "您好，请问这款游戏还能订购吗？谢谢！", "王小明", COURRIEL, None, AGENT_NAVIGATEUR),
    ("court-merci", None, "Merci", "Merci", "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("court-bravo", None, "Bravo", "Bravo !", "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("court-danke", None, "Danke", "Vielen Dank", "Anna Müller", COURRIEL, None, AGENT_NAVIGATEUR),
    ("court-test", None, "Test", "test", "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("message-vide", None, "Bonjour", "", "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("message-absent", None, "Bonjour", None, "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("rien-que-des-majuscules", None, "MERCI", "MERCI BEAUCOUP POUR CE JEU, MES ELEVES ADORENT", "MARIE DURAND", COURRIEL, None, AGENT_NAVIGATEUR),
    ("lien-seul", None, "Question", "https://exemple.org/une-page?argumentum=1", "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("courriel-seul", None, "Question", "quelquun@exemple.org", "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("telephone-seul", None, "Rappel", "0612345678", "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("reference-chiffree", None, "Commande", "RefABXQRTZKLMNPQR1234", "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("nom-compose-casse", None, "Commande", BONJOUR, "JeanPierreDeLaFontaine", COURRIEL, None, AGENT_NAVIGATEUR),
    ("sujet-compose-casse", None, "UtilisationDeVotreJeuDansUnSpectacle", "Bonjour, puis-je utiliser votre jeu dans un spectacle ?", "Claire Martin", COURRIEL, None, AGENT_NAVIGATEUR),
    ("long", None, "Utilisation de votre jeu en classe",
     "Bonjour,\n" + "Je suis enseignant et j'aimerais utiliser le jeu avec mes élèves de terminale. " * 6
     + "\nAvez-vous un tarif pour les établissements ?\nCordialement,\nPierre",
     "Pierre Martin", COURRIEL, None, AGENT_NAVIGATEUR),
]

# -----------------------------------------------------------------------------
# Execution du CONTROLEUR tel quel. Chaque cas porte ses effets attendus.
# Format : (id, recaptcha_actif, reponse_google, jeton_recaptcha, agent, sujet, message, nom,
#           courriel, leurre, attendus)
# attendus = dictionnaire : statut, protocoles, contacts, courriels, google, mailchimp,
#           workflow_lu, score, contexte, contact_score, courriel_interdits.
# -----------------------------------------------------------------------------
GOOGLE_V3 = '{"success":true,"hostname":"exemple.org","score":0.9}'
GOOGLE_V2 = '{"success":true,"hostname":"exemple.org"}'
GOOGLE_ECHEC = '{"success":false,"hostname":"exemple.org","score":0.1}'
GOOGLE_AUTRE_SITE = '{"success":true,"hostname":"autre.example","score":0.9}'
JETON_FACTICE = "jeton-factice-du-banc"


def _controleur(id, attendus, actif="1", reponse=GOOGLE_V3, jeton=JETON_FACTICE,
                sujet="Commande de deux jeux", message=BONJOUR, nom="Marie Durand",
                courriel=COURRIEL, leurre=None, agent=AGENT_NAVIGATEUR, extras=None):
    # actif : "1" = reCAPTCHA declare actif ; "0" = declare inactif ; "x" = NON declare (lire leve).
    # Les cas REFUSES utilisent "x" : si le refus lisait la configuration, il mourrait en EXC
    # au lieu de rendre 400 -- c'est la preuve d'execution que le refus precede toute config.
    # extras : cles supplementaires envoyees par le client (une cle reservee, en general).
    return (id, actif, reponse, jeton, agent, sujet, message, nom, courriel, leurre,
            dict(extras or {}), attendus)


# W2-96, P2 po-2024 (mesure du 24/12 sur l'instance de production) : le type servi SystemProtocol
# porte Title, RawData, Technical, Timestamp, SenderIP, ModuleId -- et PAS RecaptchaScore. 2sxc
# 22.01 ignore une cle que le type ne porte pas. Cinq cles de la demande sont donc ecartees par la
# ligne de protocole (Subject, Message, SenderName, SenderMail, RecaptchaScore) : le score n'y
# survit que parce qu'il est note AVANT le RawData.
# Les attributs qui restent sont ceux que la ligne porte reellement : c'est l'attendu
# "cles_protocole", mesure a l'execution. Le score n'y figure pas -- il est dans le RawData.
CLES_PROTOCOLE = "ModuleId;RawData;SenderIP;Timestamp;Title"

REFUS_CAS = {"statut": "400", "protocoles": 1, "contacts": 0, "courriels": 0, "google": 0,
         "mailchimp": 0, "workflow_lu": 0, "score": "refuse avant verification", "contexte": "oui",
         "cles_protocole": CLES_PROTOCOLE}
ADMIS_V3 = {"statut": "204", "protocoles": 1, "contacts": 1, "courriels": 1, "google": 1,
            "mailchimp": 1, "workflow_lu": 1, "score": "0.9", "contexte": "oui",
            "contact_score": 0, "contact_titre": "oui", "contact_rawdata": 1, "courriel_interdits": "aucun",
            "cles_protocole": CLES_PROTOCOLE}

CAS_CONTROLEUR = [
    # W2-96 coeur : le refus a lieu AVANT Google ET AVANT toute lecture de la configuration.
    # Sujet/nom aleatoires, message a suite de 4 : la regle du champ refuse. Configuration NON
    # declaree (actif="x") : si le refus lisait Content.Recaptcha, il mourrait en EXC, pas en 400.
    # Google n'est JAMAIS appele. Un visiteur refuse par erreur reste recuperable : la trace porte
    # IP, horodatage, module (contexte=oui), et RawData.
    _controleur("refus-nom-seul-sans-jeton",
                dict(REFUS_CAS, titre="Refus anti-robot (champ-sans-langue)"),
                actif="x", jeton=None, sujet="Question sur le jeu", message=_jeton_aleatoire(2301, 16, 4, 8),
                nom=_jeton_aleatoire(2302, 23, 5, 13)),
    _controleur("refus-sujet-seul-sans-jeton",
                dict(REFUS_CAS, titre="Refus anti-robot (champ-sans-langue)"),
                actif="x", jeton=None, sujet=_jeton_aleatoire(2303, 23, 12, 11),
                message=_jeton_aleatoire(2304, 16, 4, 8)),
    _controleur("refus-leurre-sans-jeton",
                dict(REFUS_CAS, titre="Refus anti-robot (pot-de-miel)"),
                actif="x", jeton=None, leurre="http://exemple.org/"),
    _controleur("refus-agent-sans-jeton",
                dict(REFUS_CAS, titre="Refus anti-robot (agent-utilisateur)"),
                actif="x", jeton=None, agent=AGENT_ENTRE_GUILLEMETS),
    # Le meme envoi, sujet et nom propres : ADMIS, et le score de Google est note, sans refus dessus.
    _controleur("admis-score-v3", dict(ADMIS_V3)),
    _controleur("admis-score-v3-bas",
                dict(ADMIS_V3, score="0.1"),
                reponse='{"success":true,"hostname":"exemple.org","score":0.1}'),
    _controleur("admis-sans-score-v2",
                dict(ADMIS_V3, score="absent"),
                reponse=GOOGLE_V2),
    _controleur("admis-option-recaptcha-inactive",
                dict(ADMIS_V3, google=0, score="non verifie"),
                actif="0", jeton=None),
    # Un envoi humain refuse par Google (echec ou autre site) leve, comme avant : PAS de contenu,
    # PAS de courriel. Le score n'y change rien : c'est success/hostname qui decident, pas le seuil.
    _controleur("recaptcha-echec",
                {"statut": "EXC:Exception", "protocoles": 0, "contacts": 0, "courriels": 0,
                 "google": 1, "workflow_lu": 0},
                reponse=GOOGLE_ECHEC),
    _controleur("recaptcha-autre-site",
                {"statut": "EXC:Exception", "protocoles": 0, "contacts": 0, "courriels": 0,
                 "google": 1, "workflow_lu": 0},
                reponse=GOOGLE_AUTRE_SITE),
    _controleur("recaptcha-jeton-vide",
                {"statut": "EXC:Exception", "protocoles": 0, "contacts": 0, "courriels": 0,
                 "google": 0, "workflow_lu": 0},
                jeton=""),
    # Un humain dans les huit langues, sujet compose : toujours admis, score note.
    _controleur("admis-humain-ru", dict(ADMIS_V3), sujet="Заказ", nom="Иван Иванов",
                message="Здравствуйте! Можно ли ещё заказать игру? Спасибо."),
    _controleur("admis-sujet-compose", dict(ADMIS_V3),
                sujet="UtilisationDeVotreJeuDansUnSpectacle",
                message="Bonjour, puis-je utiliser votre jeu dans un spectacle ?", nom="Claire Martin"),
    _controleur("admis-nom-compose", dict(ADMIS_V3), nom="JeanPierreDeLaFontaine"),
    # W2-96, P3 po-2024 : un client peut envoyer une cle que le controleur croyait reservee. Avec
    # Dictionary.Add, il levait ArgumentException : un 500 a la place du 400 ou du 204, et la
    # trace du refus perdue. Le controleur ECRASE ces cles. Un titre envoye par un robot ne rend
    # pas sa ligne de protocole indistinguable d'un envoi admis. Adresses de documentation (RFC
    # 5737), jamais une adresse d'un visiteur.
    _controleur("refus-titre-du-client",
                dict(REFUS_CAS, titre="Refus anti-robot (pot-de-miel)"),
                actif="x", jeton=None, leurre="http://exemple.org/",
                extras={"Title": "Titre envoye par le client"}),
    _controleur("refus-cles-reservees-du-client",
                dict(REFUS_CAS, titre="Refus anti-robot (champ-sans-langue)"),
                actif="x", jeton=None, sujet="Question sur le jeu",
                message=_jeton_aleatoire(2305, 16, 4, 8), nom=_jeton_aleatoire(2306, 23, 5, 13),
                extras={"Timestamp": "2020-01-01T00:00:00", "SenderIP": "192.0.2.1",
                        "ModuleId": "1", "RawData": "fabrique par le client"}),
    _controleur("admis-cles-reservees-du-client", dict(ADMIS_V3),
                extras={"Timestamp": "2020-01-01T00:00:00", "SenderIP": "192.0.2.1",
                        "ModuleId": "1", "EntityGuid": "11111111-1111-1111-1111-111111111111"}),
]

# Mutants d'EXECUTION : chacun change un comportement que seul le deroulement revele.
# (nom, fichier, aiguille, remplacement). Le cas qui doit l'ecarter est verifie a part.
MUTATIONS_CONTROLEUR = [
    ("refus-apres-recaptcha", "controleur",
     '    if(regleAntiRobot != null) {\n      AjouterContexte(contactFormRequest);',
     '    if(false) {\n      AjouterContexte(contactFormRequest);'),
    # Ces deux-la font lire Content.Recaptcha DANS le refus. Le texte ne change pas d'ordre ; c'est
    # l'execution qui les tue : sur un envoi refuse, la propriete Recaptcha n'existe pas, 2sxc leve.
    ("refus-lit-la-configuration", "controleur",
     "    if(regleAntiRobot != null) {\n      AjouterContexte(contactFormRequest);",
     "    if(regleAntiRobot != null) {\n      var __config = Content.Recaptcha ?? false;\n      AjouterContexte(contactFormRequest);"),
    ("verdict-conditionne-a-la-configuration", "controleur",
     "    if(regleAntiRobot != null) {\n      AjouterContexte(contactFormRequest);",
     "    if(regleAntiRobot != null && (Content.Recaptcha ?? false)) {\n      AjouterContexte(contactFormRequest);"),
    ("refus-sans-trace", "controleur",
     '      App.Data.Create("SystemProtocol", contactFormRequest);\n', ""),
    ("score-garde-dans-le-contenu", "controleur",
     '    contactFormRequest.Remove("RecaptchaScore");\n', ""),
    ("score-utilise-pour-refuser", "controleur",
     '      scoreRecaptcha = score.HasValue ? score.Value.ToString(System.Globalization.CultureInfo.InvariantCulture) : "absent";',
     '      scoreRecaptcha = score.HasValue ? score.Value.ToString(System.Globalization.CultureInfo.InvariantCulture) : "absent";\n      if(score.HasValue && score.Value < 0.5) throw new HttpResponseException(System.Net.HttpStatusCode.BadRequest);'),
    ("score-absent-lu-comme-zero", "recaptcha",
     "    Score = captchaResponse.Score;", "    Score = captchaResponse.Score ?? 0.0;"),
    ("score-jamais-note", "controleur",
     '    contactFormRequest["RecaptchaScore"] = scoreRecaptcha ?? "non verifie";\n', ""),
    # Reintroduit le score dans le paquet juste avant les courriels : le banc doit voir
    # courriel_interdits passer de « aucun » a « RecaptchaScore ». C'est le controle inverse de
    # « le score n'entre pas dans les courriels » -- sans lui, l'absence serait un non-controle.
    ("score-reintroduit-dans-le-courriel", "controleur",
     '    var sendMail = CreateInstance("Parts/SendMail.cs");',
     '    contactFormRequest["RecaptchaScore"] = scoreRecaptcha ?? "non verifie";\n    var sendMail = CreateInstance("Parts/SendMail.cs");'),
    # W2-96, P3 po-2024 : une cle RESERVEE que le client a deja envoyee ne doit pas faire lever le
    # controleur. Dictionary.Add leve ArgumentException : 500 au lieu de 400/204, trace perdue.
    ("cle-reservee-ajoutee", "controleur",
     '    formRequest["Timestamp"] = DateTime.Now;\n',
     '    formRequest.Add("Timestamp", DateTime.Now);\n'),
    # Le titre du refus est IMPOSE : un titre envoye par le client ne doit pas le remplacer.
    ("titre-de-refus-conditionne", "controleur",
     '      contactFormRequest["Title"] = "Refus anti-robot (" + regleAntiRobot + ") " + DateTime.Now.ToString("s");\n',
     '      if(!contactFormRequest.ContainsKey("Title")) contactFormRequest["Title"] = "Refus anti-robot (" + regleAntiRobot + ") " + DateTime.Now.ToString("s");\n'),
    # Le score est note AVANT le RawData, sinon il n'y entre pas : le type servi ne porte pas
    # d'attribut RecaptchaScore et la cle racine est ignoree par 2sxc.
    ("score-note-apres-le-rawdata", "controleur",
     '    contactFormRequest["RecaptchaScore"] = scoreRecaptcha ?? "non verifie";\n'
     '    // add raw-data, in case the content-type has a "RawData" field\n'
     '    contactFormRequest["RawData"] = CreateRawDataEntry(contactFormRequest);\n',
     '    // add raw-data, in case the content-type has a "RawData" field\n'
     '    contactFormRequest["RawData"] = CreateRawDataEntry(contactFormRequest);\n'
     '    contactFormRequest["RecaptchaScore"] = scoreRecaptcha ?? "non verifie";\n'),
    ("score-du-refus-note-apres-le-rawdata", "controleur",
     '      contactFormRequest["RecaptchaScore"] = "refuse avant verification";\n'
     '      // le RawData est calcule APRES le score : il le contient, et il garde la demande entiere.\n'
     '      contactFormRequest["RawData"] = CreateRawDataEntry(contactFormRequest);\n',
     '      // le RawData est calcule AVANT le score : il ne le contient pas.\n'
     '      contactFormRequest["RawData"] = CreateRawDataEntry(contactFormRequest);\n'
     '      contactFormRequest["RecaptchaScore"] = "refuse avant verification";\n'),
]

# Mutations de la garde : (nom, texte a remplacer, remplacement, None). Un mutant est tue des qu'UNE
# fixture s'ecarte de son attendu -- qu'il oublie de refuser ou qu'il refuse a tort.
MUTATIONS = [
    ("sans-regle-du-leurre",
     "    if (EstRempli(Valeur(champs, nomDuLeurre))) return ReglePotDeMiel;\n", "", None),
    ("sans-regle-du-message",
     "    foreach (var cle in ChampsDuJeton)\n    {\n      if (EstJetonAleatoire(Valeur(champs, cle))) return RegleChampSansLangue;\n    }\n", "", None),
    # W2-96 : retirer le nom de la liste des champs, puis le sujet. Les cas du 23/12 les tuent.
    ("sans-regle-du-nom",
     'public static readonly string[] ChampsDuJeton = { "Subject", "Message", "SenderName" };',
     'public static readonly string[] ChampsDuJeton = { "Subject", "Message" };', None),
    ("sans-regle-du-sujet",
     'public static readonly string[] ChampsDuJeton = { "Subject", "Message", "SenderName" };',
     'public static readonly string[] ChampsDuJeton = { "Message", "SenderName" };', None),
    ("sans-regle-de-l-agent",
     "    if (agentUtilisateur != null && agentUtilisateur.IndexOf('\"') >= 0) return RegleAgentUtilisateur;\n", "", None),
    ("suite-de-consonnes-99",
     "public const int SuiteMinimaleDeConsonnes = 5;", "public const int SuiteMinimaleDeConsonnes = 99;", None),
    ("suite-de-consonnes-4",
     "public const int SuiteMinimaleDeConsonnes = 5;", "public const int SuiteMinimaleDeConsonnes = 4;", None),
    ("longueur-99",
     "public const int LongueurMinimaleDuChamp = 12;", "public const int LongueurMinimaleDuChamp = 99;", None),
    ("majuscules-interieures-1",
     "public const int MajusculesInterieuresMinimales = 3;", "public const int MajusculesInterieuresMinimales = 1;", None),
    ("majuscules-interieures-99",
     "public const int MajusculesInterieuresMinimales = 3;", "public const int MajusculesInterieuresMinimales = 99;", None),
    ("leurre-toujours-rempli",
     "    return !string.IsNullOrEmpty((texte ?? \"\").Trim());\n", "    return true;\n", None),
    ("agent-vide-refuse",
     "    if (agentUtilisateur != null && agentUtilisateur.IndexOf('\"') >= 0) return RegleAgentUtilisateur;\n",
     "    if (string.IsNullOrEmpty(agentUtilisateur)) return RegleAgentUtilisateur;\n", None),
    ("pas-de-casse-melee",
     "    return minuscules > 0 && majusculesInterieures >= MajusculesInterieuresMinimales\n"
     "      && suiteMaximale >= SuiteMinimaleDeConsonnes;\n",
     "    return suiteMaximale >= SuiteMinimaleDeConsonnes;\n", None),
    ("guillemets-autorises",
     "    if (agentUtilisateur != null && agentUtilisateur.IndexOf('\"') >= 0) return RegleAgentUtilisateur;\n",
     "    if (agentUtilisateur == null) return RegleAgentUtilisateur;\n", None),
    ("message-non-tronque",
     "    var t = texte.Trim();\n", "    var t = texte;\n", None),
]

# Mutations du texte (controleur, gabarits) : (nom, fichier, texte a remplacer, remplacement, verification qui doit rougir)
MUTATIONS_TEXTE = [
    ("gabarit-autre-nom", "gabarit", 'var nom = "Website-" + CmsContext.Module.Id;',
     'var nom = "SiteWeb-" + CmsContext.Module.Id;', "le gabarit et la garde nomment le meme champ"),
    ("gabarit-champ-obligatoire", "gabarit", 'tabindex="-1" autocomplete="off"',
     'tabindex="-1" autocomplete="off" required', "le gabarit declare un champ texte, sans obligatoire"),
    ("formulaire-sans-leurre", "formulaire", '    @Html.Partial("shared/_PotDeMiel.cshtml")\n', "",
     "le gabarit du formulaire inclut le champ leurre"),
    ("controleur-sans-appel", "controleur",
     'CreateInstance("Parts/AntiRobot.cs").Verdict(contactFormRequest, AgentUtilisateur(), CmsContext.Module.Id)',
     "null", "le controleur appelle la garde par CreateInstance, comme le reCAPTCHA"),
    ("controleur-sans-refus", "controleur",
     "      throw new HttpResponseException(System.Net.HttpStatusCode.BadRequest);\n", "",
     "le controleur refuse avant la verification reCAPTCHA, apres la trace du protocole, avant le contenu"),
    ("controleur-sans-trace-avant-refus", "controleur",
     '      App.Data.Create("SystemProtocol", contactFormRequest);\n', "",
     "le controleur refuse avant la verification reCAPTCHA, apres la trace du protocole, avant le contenu"),
    ("controleur-refus-apres-recaptcha", "controleur",
     "      throw new HttpResponseException(System.Net.HttpStatusCode.BadRequest);\n", "",
     "le controleur refuse avant la verification reCAPTCHA, apres la trace du protocole, avant le contenu"),
    ("controleur-sans-titre-de-refus", "controleur",
     '      contactFormRequest["Title"] = "Refus anti-robot (" + regleAntiRobot + ") " + DateTime.Now.ToString("s");\n',
     "", "le controleur marque le titre du refus"),
    # Inverse l'ordre : la trace SystemProtocol et le refus viendraient APRES la lecture de
    # Content.Recaptcha. La verification d'ordre du contrat doit le voir (index(REFUS) > index(LECTURE)).
    ("controleur-verdict-apres-la-configuration", "controleur",
     "    if(regleAntiRobot != null) {",
     "    if(Content.Recaptcha ?? false) { var __premature = 1; }\n    if(regleAntiRobot != null) {",
     "le controleur refuse avant la verification reCAPTCHA, apres la trace du protocole, avant le contenu"),
    ("controleur-sans-score", "controleur",
     '    contactFormRequest["RecaptchaScore"] = scoreRecaptcha ?? "non verifie";\n',
     "", "le controleur note le score dans la ligne de protocole"),
    # W2-96, P3 po-2024 : une cle RESERVEE envoyee par le client ne doit pas faire lever le
    # controleur (Dictionary.Add -> ArgumentException -> 500 au lieu de 400/204).
    ("controleur-cle-reservee-ajoutee", "controleur",
     '    formRequest["Timestamp"] = DateTime.Now;\n',
     '    formRequest.Add("Timestamp", DateTime.Now);\n',
     "les cles que le controleur ecrit sont assignees, jamais ajoutees"),
    # Le titre du refus est IMPOSE : un titre envoye par le client ne le remplace pas.
    ("controleur-titre-de-refus-conditionne", "controleur",
     '      contactFormRequest["Title"] = "Refus anti-robot (" + regleAntiRobot + ") " + DateTime.Now.ToString("s");\n',
     '      if(!contactFormRequest.ContainsKey("Title")) contactFormRequest["Title"] = "Refus anti-robot (" + regleAntiRobot + ") " + DateTime.Now.ToString("s");\n',
     "le titre du refus est impose, sans condition"),
    # Le score est note AVANT le RawData : sinon il n'y entre pas (le type servi ne porte pas
    # d'attribut RecaptchaScore et 2sxc ignore la cle racine).
    ("controleur-score-note-apres-le-rawdata", "controleur",
     '    contactFormRequest["RecaptchaScore"] = scoreRecaptcha ?? "non verifie";\n'
     '    // add raw-data, in case the content-type has a "RawData" field\n'
     '    contactFormRequest["RawData"] = CreateRawDataEntry(contactFormRequest);\n',
     '    // add raw-data, in case the content-type has a "RawData" field\n'
     '    contactFormRequest["RawData"] = CreateRawDataEntry(contactFormRequest);\n'
     '    contactFormRequest["RecaptchaScore"] = scoreRecaptcha ?? "non verifie";\n',
     "le score est note avant le RawData, qui le porte jusqu'a la ligne de protocole"),
    ("controleur-score-du-refus-note-apres-le-rawdata", "controleur",
     '      contactFormRequest["RecaptchaScore"] = "refuse avant verification";\n'
     '      // le RawData est calcule APRES le score : il le contient, et il garde la demande entiere.\n'
     '      contactFormRequest["RawData"] = CreateRawDataEntry(contactFormRequest);\n',
     '      // le RawData est calcule AVANT le score : il ne le contient pas.\n'
     '      contactFormRequest["RawData"] = CreateRawDataEntry(contactFormRequest);\n'
     '      contactFormRequest["RecaptchaScore"] = "refuse avant verification";\n',
     "le score est note avant le RawData, qui le porte jusqu'a la ligne de protocole"),
    ("controleur-score-reste-dans-le-contenu", "controleur",
     '    contactFormRequest.Remove("RecaptchaScore");\n', "",
     "le score est retire avant la creation de l'entite du workflow"),
    ("recaptcha-sans-propriete-score", "recaptcha",
     "  public double? Score { get; private set; }\n", "",
     "la verification reCAPTCHA rend le score a qui le demande"),
]

APPEL = 'CreateInstance("Parts/AntiRobot.cs").Verdict(contactFormRequest, AgentUtilisateur(), CmsContext.Module.Id)'
TRACE = 'App.Data.Create("SystemProtocol", contactFormRequest);'
REFUS = "throw new HttpResponseException(System.Net.HttpStatusCode.BadRequest);"
CONTENU = "App.Data.Create(workflow.ContentType, contactFormRequest);"
VERIFICATION = 'CreateInstance("Parts/Recaptcha.cs")'
LECTURE_CONFIGURATION = "Content.Recaptcha ?? false"


def contrat(textes):
    """Verifications de texte : liste (nom, conforme). Un texte absent rend la verification fausse."""
    garde, gabarit, controleur, formulaire = (textes[k] for k in ("garde", "gabarit", "controleur", "formulaire"))
    prefixe = re.search(r'public const string PrefixeDuLeurre = "([^"]+)";', garde)
    nom_du_gabarit = re.search(r'var nom = "([^"]+)" \+ CmsContext\.Module\.Id;', gabarit)
    memes_noms = (prefixe is not None and nom_du_gabarit is not None
                  and prefixe.group(1) + "-" == nom_du_gabarit.group(1))
    # W2-96 : le refus vient AVANT toute lecture de la configuration (Content.Recaptcha) et avant
    # la verification reCAPTCHA, APRES la trace du protocole, AVANT l'enregistrement du contenu.
    ordre_valide = all(morceau in controleur for morceau in (TRACE, REFUS, CONTENU, LECTURE_CONFIGURATION)) and \
        controleur.index(TRACE) < controleur.index(REFUS) < controleur.index(LECTURE_CONFIGURATION) < controleur.index(CONTENU)
    # W2-96, P2 po-2024 : le type servi SystemProtocol ne porte pas d'attribut RecaptchaScore
    # (mesure du 24/12). Le score doit donc etre note AVANT le RawData, sur les deux parcours,
    # pour voyager dedans. Aiguilles avec leur retrait de ligne : la ligne du refus (6 espaces)
    # contient celle de l'admis (4 espaces) comme sous-chaine, l'inverse non.
    score_admis = '\n    contactFormRequest["RecaptchaScore"] = scoreRecaptcha ?? "non verifie";\n'
    brut_admis = '\n    contactFormRequest["RawData"] = CreateRawDataEntry(contactFormRequest);\n'
    score_refus = '\n      contactFormRequest["RecaptchaScore"] = "refuse avant verification";\n'
    brut_refus = '\n      contactFormRequest["RawData"] = CreateRawDataEntry(contactFormRequest);\n'
    titre_refus = '\n      contactFormRequest["Title"] = "Refus anti-robot (" + regleAntiRobot + ") " + DateTime.Now.ToString("s");\n'

    def avant(premier, second):
        return premier in controleur and second in controleur and controleur.index(premier) < controleur.index(second)

    return [
        ("la garde declare le prefixe du leurre", prefixe is not None),
        ("le gabarit compose le nom du leurre avec l'identifiant du module", nom_du_gabarit is not None),
        ("le gabarit et la garde nomment le meme champ", memes_noms),
        ("le gabarit declare un champ texte, sans obligatoire",
         'type="text"' in gabarit and "required" not in gabarit),
        ("le gabarit declare le champ hors ecran et silencieux",
         'aria-hidden="true"' in gabarit and "left:-10000px" in gabarit and 'tabindex="-1"' in gabarit),
        ("le controleur appelle la garde par CreateInstance, comme le reCAPTCHA", APPEL in controleur),
        ("le controleur refuse avant la verification reCAPTCHA, apres la trace du protocole, avant le contenu", ordre_valide),
        ("le controleur marque le titre du refus",
         '"Refus anti-robot (" + regleAntiRobot + ") "' in controleur),
        # W2-96, P3 po-2024 : le titre du refus est impose, sans condition. Un client qui envoie
        # son propre Title ne rend pas sa ligne indistinguable d'un envoi admis.
        ("le titre du refus est impose, sans condition",
         titre_refus in controleur
         and 'if(!contactFormRequest.ContainsKey("Title")) contactFormRequest["Title"] = "Refus anti-robot (' not in controleur),
        # W2-96, P3 po-2024 : la demande vient du client, qui peut porter une cle reservee.
        # Dictionary.Add leverait (500 au lieu de 400/204, trace perdue) : le controleur assigne.
        ("les cles que le controleur ecrit sont assignees, jamais ajoutees",
         "contactFormRequest.Add(" not in controleur and "formRequest.Add(" not in controleur),
        ("le gabarit du formulaire inclut le champ leurre",
         'Html.Partial("shared/_PotDeMiel.cshtml")' in formulaire),
        ("le controleur note le score dans la ligne de protocole",
         'contactFormRequest["RecaptchaScore"] = scoreRecaptcha ?? "non verifie";' in controleur),
        # W2-96, P2 po-2024 : le type servi ne porte pas RecaptchaScore ; 2sxc ignore la cle
        # racine. Le score n'atteint la ligne que s'il est note AVANT le RawData, sur les deux
        # parcours. Prouve aussi a l'execution : le banc lit le score DANS le RawData garde.
        ("le score est note avant le RawData, qui le porte jusqu'a la ligne de protocole",
         avant(score_admis, brut_admis) and avant(score_refus, brut_refus)),
        # Le banc doit rester fidele au type servi : sinon il laisse croire qu'une cle racine se
        # persiste. Les six attributs mesures le 24/12 sur l'instance de production (ContentTypeId 315).
        ("le banc reproduit les attributs du type de protocole servi",
         'new string[] { "Title", "RawData", "Technical", "Timestamp", "SenderIP", "ModuleId" }' in HARNAIS_CONTROLEUR),
        ("le score est retire avant la creation de l'entite du workflow",
         'contactFormRequest.Remove("RecaptchaScore");' in controleur
         and CONTENU in controleur
         and controleur.index('contactFormRequest.Remove("RecaptchaScore");') < controleur.index(CONTENU)),
        # Le score est retire AVANT App.Data.Create : il n'atteint donc jamais les courriels. Il ne
        # doit PAS reapparaitre dans le RemoveKeys de fin (ce serait du code mort, inutile et
        # trompeur) : une seule suppression, prouvee par l'execution (courriel_interdits=aucun).
        ("le score n'est retire qu'une fois, avant l'enregistrement du contenu",
         controleur.count('Remove("RecaptchaScore")') == 1
         and '"Timestamp", "RecaptchaScore"' not in controleur),
        ("la verification reCAPTCHA rend le score a qui le demande",
         "public double? Score { get; private set; }" in textes["recaptcha"]),
    ]


def b64(texte):
    return "-" if texte is None else base64.b64encode(texte.encode("utf-8")).decode("ascii")


def ecrire_cas(chemin, cas):
    lignes = ["\t".join([c[0], c[1] or "-"] + [b64(v) for v in c[2:]]) for c in cas]
    chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8", newline="\n")


def lire_cas(chemin):
    """Lit un fichier de cas exterieur (option --corpus) ; les valeurs ne sont jamais affichees."""
    cas = []
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        if not ligne.strip():
            continue
        f = ligne.split("\t")
        valeurs = [None if v == "-" else base64.b64decode(v).decode("utf-8") for v in f[2:]]
        cas.append((f[0], None if f[1] == "-" else f[1]) + tuple(valeurs))
    return cas


def compiler(sortie, garde, nom):
    """Compile le harnais + la base vide + la garde (telle quelle) avec csc.exe ; None si refuse."""
    harnais = sortie / "Harnais.cs"
    base = sortie / "Base2sxc.cs"
    cible = sortie / (nom + ".exe")
    harnais.write_text(HARNAIS, encoding="utf-8", newline="\n")
    base.write_text(BASE_2SXC, encoding="utf-8", newline="\n")
    cmd = [str(CSC), "/nologo", "/warn:0", "/target:exe", "/out:" + str(cible), str(harnais), str(base), str(garde)]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180, creationflags=PRIORITE)
    if proc.returncode != 0 or not cible.exists():
        return None, (proc.stdout + proc.stderr).strip()
    return cible, ""


def jouer(executable, cas, sortie):
    fichier = sortie / "cas.tsv"
    ecrire_cas(fichier, cas)
    proc = subprocess.run([str(executable), str(fichier), str(MODULE)], capture_output=True, text=True,
                          encoding="utf-8", timeout=180, creationflags=PRIORITE)
    verdicts = {}
    for ligne in proc.stdout.splitlines():
        f = ligne.split("\t")
        if len(f) == 2:
            verdicts[f[0]] = None if f[1] == "-" else f[1]
    return verdicts, proc.returncode, proc.stderr


def compiler_controleur(sortie, textes, nom):
    """Compile TEL QUEL FormController.cs + AntiRobot.cs + Recaptcha.cs sur la base 2sxc factice.

    Seuls les fichiers sains sont lus depuis le depot ; un mutant est ecrit dans le dossier de
    sortie et compile a la place. Retourne (executable, erreur) ; executable None si refuse."""
    sources = []
    for cle, contenu in (("harnais", HARNAIS_CONTROLEUR), ("webclient", WEBCLIENT_FACTICE),
                         ("garde", textes["garde"]), ("controleur", textes["controleur"]),
                         ("recaptcha", textes["recaptcha"])):
        chemin = sortie / ("%s_%s.cs" % (nom, cle))
        chemin.write_text(contenu, encoding="utf-8", newline="\n")
        sources.append(str(chemin))
    cible = sortie / (nom + ".exe")
    cmd = [str(CSC), "/nologo", "/warn:0", "/target:exe", "/out:" + str(cible)] + sources
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=240, creationflags=PRIORITE)
    if proc.returncode != 0 or not cible.exists():
        return None, (proc.stdout + proc.stderr).strip()
    return cible, ""


def ecrire_cas_controleur(chemin, cas):
    lignes = []
    for c in cas:
        id, actif, reponse, jeton, agent, sujet, message, nom, courriel, leurre, extras, _ = c
        ligne = [id, actif, b64(reponse), b64(jeton), b64(agent),
                 b64(sujet), b64(message), b64(nom), b64(courriel), b64(leurre)]
        for cle in sorted(extras):
            ligne += [cle, b64(extras[cle])]
        lignes.append("\t".join(ligne))
    chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8", newline="\n")


def jouer_controleur(executable, cas, sortie):
    """Retourne {id: {champ: valeur}} ; les valeurs saisies ne sont jamais relues."""
    fichier = sortie / "cas_controleur.tsv"
    ecrire_cas_controleur(fichier, cas)
    proc = subprocess.run([str(executable), str(fichier)], capture_output=True, text=True,
                          encoding="utf-8", timeout=240, creationflags=PRIORITE)
    effets = {}
    for ligne in proc.stdout.splitlines():
        f = ligne.split("\t")
        if len(f) < 3:
            continue
        mesures = {"statut": f[1]}
        for morceau in f[2:]:
            if "=" not in morceau:
                continue
            cle, val = morceau.split("=", 1)
            mesures[cle] = int(val) if val.isdigit() else val
        effets[f[0]] = mesures
    return effets, proc.returncode, proc.stderr


def ecarts_controleur(cas, effets):
    """Pour chaque cas, la liste des champs attendus qui different. Un ecart = un comportement faux."""
    ecarts = {}
    for c in cas:
        id, attendus = c[0], c[-1]
        obtenu = effets.get(id)
        if obtenu is None:
            ecarts[id] = ["aucune ligne produite"]
            continue
        faux = []
        for cle, val in attendus.items():
            recu = obtenu.get(cle)
            if cle == "statut" and isinstance(val, str) and val.startswith("EXC:"):
                if not (isinstance(recu, str) and recu.startswith(val)):
                    faux.append("statut attendu %s*, obtenu %s" % (val, recu))
            elif recu != val:
                faux.append("%s attendu %r, obtenu %r" % (cle, val, recu))
        if faux:
            ecarts[id] = faux
    return ecarts


def main():
    arguments = sys.argv[1:]

    corpus = None
    i = 0
    while i < len(arguments):
        if arguments[i] == "--corpus" and i + 1 < len(arguments):
            corpus = pathlib.Path(arguments[i + 1])
            i += 2
        else:
            raise SystemExit("argument inconnu : " + arguments[i])

    if not CSC.exists():
        print("NON APPLICABLE : compilateur C# 5 introuvable (" + str(CSC) + ") ; positionner W280_CSC.")
        return 3
    for cle, fichier in FICHIERS.items():
        if not fichier.exists():
            print("ROUGE : fichier absent : " + fichier.name)
            return 1
    textes = {cle: fichier.read_text(encoding="utf-8") for cle, fichier in FICHIERS.items()}

    sortie = SORTIE_DEFAUT
    sortie.mkdir(parents=True, exist_ok=True)
    rapport, vert = [], True

    # 1. verifications de texte, sur les fichiers sains
    rapport.append("[1] Contrat de texte (%d verifications)" % len(contrat(textes)))
    sains = dict(textes)
    for nom, ok in contrat(textes):
        rapport.append("  %s  %s" % ("VERTE" if ok else "ROUGE", nom))
        vert = vert and ok

    # 2. chaque verification de texte, sur une version mutee de la ligne qu'elle regarde
    rapport.append("[2] Mutations du texte (%d) : chacune doit faire rougir sa verification" % len(MUTATIONS_TEXTE))
    for nom, cle, aiguille, remplacement, visee in MUTATIONS_TEXTE:
        if textes[cle].count(aiguille) != 1:
            rapport.append("  ROUGE  %s : cible introuvable ou non unique (%d)" % (nom, textes[cle].count(aiguille)))
            vert = False
            continue
        empoisonne = dict(textes)
        empoisonne[cle] = textes[cle].replace(aiguille, remplacement)
        rougit = [n for n, ok in contrat(empoisonne) if not ok]
        ok = visee in rougit
        rapport.append("  %s  %s : %s" % ("VERTE" if ok else "ROUGE", nom, "vu" if ok else "INVISIBLE"))
        vert = vert and ok

    # 3. la garde saine sur les fixtures : tout conforme
    rapport.append("[3] Garde saine sur %d fixtures (compilateur C# 5)" % len(CAS))
    executable, erreur = compiler(sortie, FICHIERS["garde"], "Banc_garde")
    if executable is None:
        rapport.append("  ROUGE  compilation refusee : " + erreur[:600])
        vert = False
    else:
        verdicts, code, err = jouer(executable, CAS, sortie)
        non_conformes = [c for c in CAS if verdicts.get(c[0]) != c[1]]
        ok = not non_conformes and code == 0
        rapport.append("  %s  %d/%d verdicts conformes (code de sortie %d)"
                       % ("VERTE" if ok else "ROUGE", len(CAS) - len(non_conformes), len(CAS), code))
        for c in non_conformes:
            rapport.append("    %s : attendu %s, obtenu %s" % (c[0], c[1] or "admis", verdicts.get(c[0], "?") or "admis"))
        if err.strip():
            rapport.append("    stderr : " + err.strip()[:300])
        vert = vert and ok

    # 4. mutants de la garde : chacun doit etre tue par au moins une fixture
    rapport.append("[4] Mutants de la garde (%d) : chacun doit etre tue" % len(MUTATIONS))
    for nom, aiguille, remplacement, _ in MUTATIONS:
        if textes["garde"].count(aiguille) != 1:
            rapport.append("  ROUGE  %s : cible introuvable ou non unique (%d)" % (nom, textes["garde"].count(aiguille)))
            vert = False
            continue
        mutant = sortie / ("Mutant_" + nom + ".cs")
        mutant.write_text(textes["garde"].replace(aiguille, remplacement), encoding="utf-8", newline="\n")
        executable_m, erreur = compiler(sortie, mutant, "Banc_" + nom)
        if executable_m is None:
            rapport.append("  ROUGE  %s : ne compile pas (%s)" % (nom, erreur[:200]))
            vert = False
            continue
        verdicts_m, _, _ = jouer(executable_m, CAS, sortie)
        tues = [c[0] for c in CAS if verdicts_m.get(c[0]) != c[1]]
        rapport.append("  %s  %s : %s%s" % ("VERTE" if tues else "ROUGE", nom, "tue" if tues else "SURVIT",
                                             " par " + ", ".join(tues[:4]) if tues else ""))
        vert = vert and bool(tues)

    # 5. corpus exterieur (optionnel) : comptages seuls
    if corpus is not None:
        rapport.append("[5] Corpus exterieur %s : comptages seuls, aucune valeur affichee" % corpus.name)
        if executable is None:
            rapport.append("  NON JOUE : la garde saine n'a pas compile")
            vert = False
        else:
            externes = lire_cas(corpus)
            verdicts_x, code_x, _ = jouer(executable, externes, sortie)
            comptes = {}
            for c in externes:
                cle = (str(c[1]), str(verdicts_x.get(c[0], "absent")))
                comptes[cle] = comptes.get(cle, 0) + 1
            conforme = code_x == 0 and all(verdicts_x.get(c[0]) == c[1] for c in externes)
            rapport.append("  %s  code de sortie %d ; attendu -> obtenu : nombre"
                           % ("VERTE" if conforme else "ROUGE", code_x))
            for (attendu, obtenu), n in sorted(comptes.items()):
                rapport.append("    %-22s -> %-22s : %d" % (attendu, obtenu, n))
            vert = vert and conforme

    # 6. execution du controleur TEL QUEL : parcours refuse et admis, effets mesures
    rapport.append("[6] Execution du controleur (%d cas) : effets mesures, pas de valeurs relues" % len(CAS_CONTROLEUR))
    exe_ctrl, erreur_c = compiler_controleur(sortie, textes, "Banc_controleur")
    if exe_ctrl is None:
        rapport.append("  ROUGE  compilation refusee : " + erreur_c[:2000])
        vert = False
    else:
        effets, code_c, err_c = jouer_controleur(exe_ctrl, CAS_CONTROLEUR, sortie)
        ecarts = ecarts_controleur(CAS_CONTROLEUR, effets)
        ok = not ecarts and code_c == 0
        rapport.append("  %s  %d/%d cas conformes (code de sortie %d)"
                       % ("VERTE" if ok else "ROUGE", len(CAS_CONTROLEUR) - len(ecarts), len(CAS_CONTROLEUR), code_c))
        for id, faux in ecarts.items():
            for ligne in faux:
                rapport.append("    %s : %s" % (id, ligne))
        if err_c.strip():
            rapport.append("    stderr : " + err_c.strip()[:600])
        vert = vert and ok

        # 7. mutants d'execution : chacun doit ecarter au moins un cas de son attendu
        rapport.append("[7] Mutants d'execution (%d) : chacun doit ecarter au moins un cas" % len(MUTATIONS_CONTROLEUR))
        for nom, cle, aiguille, remplacement in MUTATIONS_CONTROLEUR:
            if textes[cle].count(aiguille) != 1:
                rapport.append("  ROUGE  %s : cible introuvable ou non unique (%d)" % (nom, textes[cle].count(aiguille)))
                vert = False
                continue
            empoisonne = dict(textes)
            empoisonne[cle] = textes[cle].replace(aiguille, remplacement)
            exe_m, err_m = compiler_controleur(sortie, empoisonne, "Banc_ctrl_" + nom)
            if exe_m is None:
                rapport.append("  ROUGE  %s : ne compile pas (%s)" % (nom, err_m[:400]))
                vert = False
                continue
            effets_m, _, _ = jouer_controleur(exe_m, CAS_CONTROLEUR, sortie)
            tues = sorted(ecarts_controleur(CAS_CONTROLEUR, effets_m))
            rapport.append("  %s  %s : %s%s" % ("VERTE" if tues else "ROUGE", nom,
                                                "tue" if tues else "SURVIT",
                                                " par " + ", ".join(tues[:4]) if tues else ""))
            vert = vert and bool(tues)

    print("\n".join(rapport))
    print("BANC " + ("VERT" if vert else "ROUGE"))
    return 0 if vert else 1


if __name__ == "__main__":
    sys.exit(main())
