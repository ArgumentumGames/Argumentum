using System;
using System.Collections.Generic;

// W2-80 -- anti-robot guard of the contact form (issue #2642).
//
// AntiRobotRegles is a PURE decision: no network, no write, no 2sxc service.
// tools/test_2642-w280-garde-anti-robot.py compiles this file as-is, with the C# 5 compiler,
// and exercises it on fixtures.
// AntiRobot is the thin 2sxc wrapper: api/FormController.cs gets it through
// CreateInstance, exactly like Parts/Recaptcha.cs.
//
// Three rules; each refuses a submission that matches it. They target the tool seen on
// 2026-12-01 and 2026-12-19 (every field filled with a random string, three posts at once).
// They do NOT recognise spam written in plain language.
//   pot-de-miel         the hidden decoy field has been filled
//   champ-sans-langue   ONE of Subject, Message or SenderName is a lone token: ASCII letters
//                       only, no space, three capital letters inside the word, a run of five
//                       consonants. One such field is enough to refuse.
//   agent-utilisateur   the User-Agent header contains a double quote (no browser sends one)
// Verdict returns null when the submission is admitted, else the name of the rule that refuses it.
public class AntiRobot : Custom.Hybrid.Code12
{
  public string Verdict(IDictionary<string, object> champs, string agentUtilisateur, int moduleId)
  {
    return AntiRobotRegles.Decider(champs, agentUtilisateur, AntiRobotRegles.PrefixeDuLeurre + "-" + moduleId);
  }
}

public static class AntiRobotRegles
{
  public const string ReglePotDeMiel = "pot-de-miel";
  public const string RegleChampSansLangue = "champ-sans-langue";
  public const string RegleAgentUtilisateur = "agent-utilisateur";

  // Name of the decoy field WITHOUT the "-<ModuleId>" suffix: shared/_PotDeMiel.cshtml composes both.
  public const string PrefixeDuLeurre = "Website";

  // The three text fields of the contact form the random-token rule looks at. One field that
  // matches is enough (W2-96, #2642): on 2026-12-23 the tool passed the reCAPTCHA with a message
  // whose longest run of consonants was 4 -- under the threshold -- while its subject and name
  // were random tokens. The rule of the message alone would have admitted it.
  public static readonly string[] ChampsDuJeton = { "Subject", "Message", "SenderName" };

  // Thresholds of the rule "champ-sans-langue": minimum length of the field, minimum number of
  // capital letters inside the word, minimum run of consonants -- ONE set of thresholds for the
  // three fields. The run of five consonants stays what it is: it is what keeps a real word of the
  // site's languages out of the rule. The capital-letter threshold keeps a compound word out:
  // "Entschuldigung" has a run of five consonants, but no capital letter inside.
  public const int LongueurMinimaleDuChamp = 12;
  public const int MajusculesInterieuresMinimales = 3;
  public const int SuiteMinimaleDeConsonnes = 5;

  private const string Voyelles = "aeiouyAEIOUY";

  public static string Decider(IDictionary<string, object> champs, string agentUtilisateur, string nomDuLeurre)
  {
    if (EstRempli(Valeur(champs, nomDuLeurre))) return ReglePotDeMiel;
    foreach (var cle in ChampsDuJeton)
    {
      if (EstJetonAleatoire(Valeur(champs, cle))) return RegleChampSansLangue;
    }
    if (agentUtilisateur != null && agentUtilisateur.IndexOf('"') >= 0) return RegleAgentUtilisateur;
    return null;
  }

  // A lone token of ASCII letters: long enough, at least three capital letters inside the word,
  // and a run of consonants the site's languages do not produce in such a word. Any other
  // character (space, digit, punctuation, accent, other alphabet) makes it a message and stops the rule.
  public static bool EstJetonAleatoire(string texte)
  {
    if (texte == null) return false;
    var t = texte.Trim();
    if (t.Length < LongueurMinimaleDuChamp) return false;

    var suiteDeConsonnes = 0;
    var suiteMaximale = 0;
    var majusculesInterieures = 0;
    var minuscules = 0;
    var position = 0;
    foreach (var c in t)
    {
      if ((c < 'A' || c > 'Z') && (c < 'a' || c > 'z')) return false;
      if (c >= 'A' && c <= 'Z')
      {
        if (position > 0) majusculesInterieures++;
      }
      else
      {
        minuscules++;
      }
      position++;
      suiteDeConsonnes = Voyelles.IndexOf(c) >= 0 ? 0 : suiteDeConsonnes + 1;
      if (suiteDeConsonnes > suiteMaximale) suiteMaximale = suiteDeConsonnes;
    }
    return minuscules > 0 && majusculesInterieures >= MajusculesInterieuresMinimales
      && suiteMaximale >= SuiteMinimaleDeConsonnes;
  }

  // Value of a key, looked up regardless of case, as text; null when missing or null.
  public static string Valeur(IDictionary<string, object> champs, string cle)
  {
    if (champs == null || cle == null) return null;
    object brut;
    if (!champs.TryGetValue(cle, out brut))
    {
      brut = null;
      foreach (var paire in champs)
      {
        if (string.Equals(paire.Key, cle, StringComparison.OrdinalIgnoreCase))
        {
          brut = paire.Value;
          break;
        }
      }
    }
    if (brut == null) return null;
    var texte = brut as string;
    return texte ?? brut.ToString();
  }

  public static bool EstRempli(string texte)
  {
    return !string.IsNullOrEmpty((texte ?? "").Trim());
  }
}
