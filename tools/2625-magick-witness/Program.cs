using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using Argumentum.AssetConverter;
using ImageMagick;

// Témoin d'image avant/après pour la montée de Magick.NET (15.0.0 -> 15.1.2).
// Rejoue les opérations de la chaîne de rendu (ImageHelper) sur un échantillon
// figé d'images réelles du dépôt, et écrit un manifeste de signatures par étape.
//
// Modes :
//   --manifest <fichier>   écrit le manifeste (une ligne par image)
//   --out <dossier>        dossier des images écrites (optionnel)
//   --control              variante du témoin inverse (géométrie 71x120 au lieu
//                          de 70x120) : les signatures DOIVENT différer
//   --inputs <fichier>     liste des images à traiter (une par ligne)
//   --compare <dirA> <dirB>  compare deux dossiers d'images pixel par pixel
//   --geometry <W>x<H>     géométrie en mm (défaut 70x120) ; 63.5x88.9, 66x66, 69x69, 72x72
//                          sont les autres valeurs de WebBasedGeneratorConfig.cs
//   --no-resample          chaîne réelle à TargetDensity = 0 (le défaut de tous les
//                          documents) : pas de Resample, écriture après ResizeInMM

internal static class Program
{
    private static string Sha256(byte[] bytes)
    {
        using (var sha = SHA256.Create())
        {
            return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", string.Empty).ToLowerInvariant();
        }
    }

    private static string Sha256File(string path)
    {
        using (var sha = SHA256.Create())
        {
            using (var stream = File.OpenRead(path))
            {
                return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", string.Empty).ToLowerInvariant();
            }
        }
    }

    private static int Main(string[] args)
    {
        string manifest = null;
        string outDir = null;
        string inputsFile = null;
        bool control = false;
        string compareA = null;
        string compareB = null;
        string geometry = null;
        bool noResample = false;

        for (int i = 0; i < args.Length; i++)
        {
            switch (args[i])
            {
                case "--manifest": manifest = args[++i]; break;
                case "--out": outDir = args[++i]; break;
                case "--inputs": inputsFile = args[++i]; break;
                case "--control": control = true; break;
                case "--compare": compareA = args[++i]; compareB = args[++i]; break;
                case "--geometry": geometry = args[++i]; break;
                case "--no-resample": noResample = true; break;
                default:
                    Console.Error.WriteLine("argument inconnu : " + args[i]);
                    return 2;
            }
        }

        if (compareA != null)
        {
            return Compare(compareA, compareB);
        }

        if (manifest == null || inputsFile == null)
        {
            Console.Error.WriteLine("usage : --manifest <f> --inputs <f> [--out <dossier>] [--control]");
            return 2;
        }

        if (outDir != null)
        {
            Directory.CreateDirectory(outDir);
        }

        decimal widthMm = control ? 71m : 70m;
        decimal heightMm = 120m;
        if (geometry != null)
        {
            var parts = geometry.Split('x');
            if (parts.Length != 2)
            {
                Console.Error.WriteLine("géométrie attendue : <W>x<H>, reçu " + geometry);
                return 2;
            }
            widthMm = decimal.Parse(parts[0], CultureInfo.InvariantCulture);
            heightMm = decimal.Parse(parts[1], CultureInfo.InvariantCulture);
        }

        var inputs = File.ReadAllLines(inputsFile, Encoding.UTF8)
            .Select(l => l.Trim())
            .Where(l => l.Length > 0)
            .ToList();

        var sb = new StringBuilder();
        sb.AppendLine("# magick-version=" + MagickNET.Version);
        sb.AppendLine("# magick-assembly=" + typeof(MagickImage).Assembly.GetName().Version);
        sb.AppendLine("# geometry-mm=" + widthMm.ToString(CultureInfo.InvariantCulture) + "x" + heightMm.ToString(CultureInfo.InvariantCulture));
        sb.AppendLine("# no-resample=" + (noResample ? "true" : "false"));
        sb.AppendLine("# inputs=" + inputs.Count);
        sb.AppendLine("# format=path|raw|strip|resize|resample|cmyk|file|width|height");

        int failures = 0;

        foreach (var input in inputs)
        {
            try
            {
                string raw;
                string strip;
                string resize;
                string resample;
                string cmyk;
                string fileHash;
                int w;
                int h;

                using (var image = ImageHelper.LoadImageFromPath(input))
                {
                    raw = Sha256(image.ToByteArray(MagickFormat.Rgba));

                    image.StripAlphaOnWhite();
                    strip = Sha256(image.ToByteArray(MagickFormat.Rgba));

                    image.Density = new Density(300, DensityUnit.PixelsPerInch);
                    image.ResizeInMM(widthMm, heightMm, 0m);
                    resize = Sha256(image.ToByteArray(MagickFormat.Rgba));

                    if (noResample)
                    {
                        resample = "-";
                    }
                    else
                    {
                        image.Resample(300, 300);
                        resample = Sha256(image.ToByteArray(MagickFormat.Rgba));
                    }
                    w = (int)image.Width;
                    h = (int)image.Height;

                    if (outDir != null)
                    {
                        image.Write(Path.Combine(outDir, Path.GetFileName(input)));
                    }
                }

                if (outDir != null)
                {
                    fileHash = Sha256File(Path.Combine(outDir, Path.GetFileName(input)));
                }
                else
                {
                    fileHash = "-";
                }

                using (var cmykImage = ImageHelper.LoadImageFromPath(input))
                {
                    cmykImage.ConvertToCmyk();
                    cmyk = Sha256(cmykImage.ToByteArray(MagickFormat.Rgba));
                }

                sb.AppendLine(string.Join("|", new[] { input, raw, strip, resize, resample, cmyk, fileHash, w.ToString(CultureInfo.InvariantCulture), h.ToString(CultureInfo.InvariantCulture) }));
            }
            catch (Exception ex)
            {
                failures++;
                sb.AppendLine(string.Join("|", new[] { input, "ERROR", ex.GetType().Name + ": " + ex.Message, "-", "-", "-", "-", "-", "-" }));
            }
        }

        sb.AppendLine("# failures=" + failures);

        File.WriteAllText(manifest, sb.ToString(), new UTF8Encoding(false));

        Console.WriteLine("Magick.NET " + MagickNET.Version + " — assembly " + typeof(MagickImage).Assembly.GetName().Version);
        Console.WriteLine("inputs=" + inputs.Count + " failures=" + failures);
        Console.WriteLine("manifest=" + manifest);

        return failures == 0 ? 0 : 1;
    }

    private static int Compare(string dirA, string dirB)
    {
        var files = Directory.GetFiles(dirA)
            .Select(Path.GetFileName)
            .OrderBy(n => n, StringComparer.Ordinal)
            .ToList();

        int compared = 0;
        int missing = 0;
        long pixelsTotal = 0;
        long pixelsDiffering = 0;
        long pixelsDifferingMoreThan1 = 0;
        long sumDelta = 0;
        int maxDelta = 0;
        int identical = 0;
        int pngCompared = 0;
        int pngIdentical = 0;
        var worst = new List<Tuple<long, string>>();

        foreach (var name in files)
        {
            string pathA = Path.Combine(dirA, name);
            string pathB = Path.Combine(dirB, name);
            if (!File.Exists(pathB))
            {
                missing++;
                continue;
            }

            using (var a = new MagickImage(pathA))
            using (var b = new MagickImage(pathB))
            {
                if (a.Width != b.Width || a.Height != b.Height)
                {
                    Console.WriteLine("DIMENSIONS DIFFERENTES " + name + " : " + a.Width + "x" + a.Height + " vs " + b.Width + "x" + b.Height);
                    missing++;
                    continue;
                }

                byte[] ba = a.ToByteArray(MagickFormat.Rgba);
                byte[] bb = b.ToByteArray(MagickFormat.Rgba);

                long filePixelsDiffering = 0;
                long filePixelsMoreThan1 = 0;
                long fileSumDelta = 0;
                int fileMaxDelta = 0;

                for (int i = 0; i < ba.Length; i += 4)
                {
                    int pixelMax = 0;
                    int pixelSum = 0;
                    for (int c = 0; c < 4; c++)
                    {
                        int delta = Math.Abs(ba[i + c] - bb[i + c]);
                        pixelSum += delta;
                        if (delta > pixelMax)
                        {
                            pixelMax = delta;
                        }
                    }

                    if (pixelMax > 0)
                    {
                        filePixelsDiffering++;
                        fileSumDelta += pixelSum;
                        if (pixelMax > fileMaxDelta)
                        {
                            fileMaxDelta = pixelMax;
                        }
                        if (pixelMax > 1)
                        {
                            filePixelsMoreThan1++;
                        }
                    }
                }

                long filePixels = ba.Length / 4;
                compared++;
                pixelsTotal += filePixels;
                pixelsDiffering += filePixelsDiffering;
                pixelsDifferingMoreThan1 += filePixelsMoreThan1;
                sumDelta += fileSumDelta;
                if (fileMaxDelta > maxDelta)
                {
                    maxDelta = fileMaxDelta;
                }
                if (filePixelsDiffering == 0)
                {
                    identical++;
                }
                if (name.EndsWith(".png", StringComparison.OrdinalIgnoreCase))
                {
                    pngCompared++;
                    if (filePixelsDiffering == 0)
                    {
                        pngIdentical++;
                    }
                }

                worst.Add(Tuple.Create(filePixelsDiffering, name + " : pixels differents " + filePixelsDiffering + "/" + filePixels
                    + " (" + (100.0 * filePixelsDiffering / filePixels).ToString("F2", CultureInfo.InvariantCulture)
                    + " %), delta max " + fileMaxDelta + ", delta moyen par pixel "
                    + (fileSumDelta / (double)Math.Max(1, filePixels)).ToString("F4", CultureInfo.InvariantCulture)));
            }
        }

        Console.WriteLine("fichiers compares=" + compared + " (dont PNG " + pngCompared + ", manquants " + missing + ")");
        Console.WriteLine("images strictement identiques=" + identical + " (PNG : " + pngIdentical + "/" + pngCompared + ")");
        Console.WriteLine("pixels compares=" + pixelsTotal);
        Console.WriteLine("pixels differents=" + pixelsDiffering + " (" + (100.0 * pixelsDiffering / Math.Max(1, pixelsTotal)).ToString("F4", CultureInfo.InvariantCulture) + " %)");
        Console.WriteLine("pixels differents de plus de 1=" + pixelsDifferingMoreThan1 + " (" + (100.0 * pixelsDifferingMoreThan1 / Math.Max(1, pixelsTotal)).ToString("F4", CultureInfo.InvariantCulture) + " %)");
        Console.WriteLine("delta max=" + maxDelta + " ; somme des deltas=" + sumDelta);
        Console.WriteLine("delta moyen par pixel=" + (sumDelta / (double)Math.Max(1, pixelsTotal)).ToString("F6", CultureInfo.InvariantCulture));
        foreach (var t in worst.OrderByDescending(t => t.Item1).Take(3).Concat(worst.OrderBy(t => t.Item1).Take(3)))
        {
            Console.WriteLine("  " + t.Item2);
        }

        return 0;
    }
}
