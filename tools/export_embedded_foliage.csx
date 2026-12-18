using System.Text.Json;
using System.Reflection;
using System.Globalization;
using GBX.NET.PAK;
using GBX.NET.Engines.Plug;
using GBX.NET.Engines.MwFoundations;

var cli = Assembly.GetEntryAssembly();
var flags = BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
var resolve = cli.GetType("GbxCLI.PakFileHashes").GetMethod("ResolvePath", flags);
var load = cli.GetType("GbxCLI.PakLoader").GetMethod("ParseAsync", flags);
var output = Path.GetFullPath(Args[1]);
Directory.CreateDirectory(Path.Combine(output, "images"));
var wanted = JsonSerializer.Deserialize<string[]>(File.ReadAllText(Args[2]));
var datasets = new Dictionary<string, object>();
var models = new Dictionary<string, object>();
var atlases = new Dictionary<string, object>();
var errors = new List<object>();
object Fields(object value) => value.GetType().GetProperties()
    .Where(p => p.Name.StartsWith("U") && int.TryParse(p.Name.Substring(1), out _))
    .ToDictionary(p => p.Name, p => p.GetValue(value) is IFormattable f
        ? f.ToString(null, CultureInfo.InvariantCulture) : p.GetValue(value)?.ToString());
foreach (var env in new[] { "BlueBay", "GreenCoast", "RedIsland", "WhiteShore" })
{
    var archive = Path.Combine(Args[0], env + ".pak");
    using (var input = File.OpenRead(archive))
    {
        var loading = (Task<(Pak Pak, bool HasKey)>)load.Invoke(null, new object[] { input, archive, System.Threading.CancellationToken.None });
        var loaded = await loading;
        using (var pak = loaded.Pak)
        {
            var files = pak.Files.ToDictionary(p => ((string)resolve.Invoke(null, new object[] { p.Key })).Replace('\\', '/'), p => p.Value, StringComparer.OrdinalIgnoreCase);
            PakFile Find(string path)
            {
                if (files.TryGetValue(path, out var direct)) return direct;
                var parts = path.Split('/');
                for (var split = parts.Length - 1; split >= 0; split--)
                {
                    var name = string.Join("\\", parts.Skip(split));
                    var hash = GBX.NET.Crypto.MD5.Compute136(name);
                    var candidate = string.Join("/", parts.Take(split).Append(hash));
                    if (files.TryGetValue(candidate, out var found)) return found;
                }
                throw new FileNotFoundException(path);
            }
            string Canonical(Gbx g, string from, string reference)
            {
                var r = reference.Replace('\\', '/');
                if (r.StartsWith(env + "/", StringComparison.OrdinalIgnoreCase)) return r;
                var baseParts = from.Split('/').SkipLast(1).ToList();
                for (var i = 0; i < (g.RefTable?.AncestorLevel ?? 0); i++) baseParts.RemoveAt(baseParts.Count - 1);
                foreach (var part in r.Split('/'))
                {
                    if (part == "..") baseParts.RemoveAt(baseParts.Count - 1);
                    else if (part != ".") baseParts.Add(part);
                }
                return string.Join("/", baseParts);
            }
            async Task<Gbx> Read(string path) => await pak.OpenGbxFileAsync(Find(path));
            async Task<string> Atlas(string path)
            {
                if (atlases.ContainsKey(path)) return path;
                var g = await Read(path);
                var b = (CPlugBitmap)g.Node;
                var imageRef = b.References.Image?.File?.FilePath;
                if (imageRef == null) throw new Exception("Atlas has no external image: " + path);
                var imagePath = Canonical(g, path, imageRef);
                var image = Find(imagePath);
                var filename = "images/" + env + "-" + GBX.NET.Crypto.MD5.Compute136(imagePath) + ".dds";
                using (var stream = pak.OpenFile(image, out _))
                {
                    var bytes = new byte[image.UncompressedSize];
                    stream.ReadExactly(bytes);
                    File.WriteAllBytes(Path.Combine(output, filename), bytes);
                }
                atlases[path] = new { file = filename, source = imagePath,
                    entries = b.Atlas?.SubTextures?.Select(v => Fields(v)).ToArray() ?? Array.Empty<object>() };
                return path;
            }
            async Task<string> Model(string path)
            {
                if (models.ContainsKey(path)) return path;
                var g = await Read(path);
                var m = (CPlugDecalModel)g.Node;
                var sprite = m.References.Sprite3dBitmap?.File?.FilePath;
                var diffuse = m.References.DiffuseA?.File?.FilePath;
                var bitmap = sprite ?? diffuse;
                string atlas = null;
                if (bitmap != null) atlas = await Atlas(Canonical(g, path, bitmap));
                models[path] = new { path, mode = sprite != null ? "sprite" : m.Solid != null ? "solid" : "ground",
                    atlas, group = m.Sprite3dGroupId, m.MaxAngleN3dCos, m.MaxAngleNCos, m.MinAngleN3d,
                    m.TexelByMeter, m.FadeNormalAndZ, m.RandomInstances,
                    solidReference = m.References.Solid?.File?.FilePath,
                    macroCount = m.MacroDecalSets?.Length ?? 0,
                    diffuseRef = m.DiffuseARef };
                return path;
            }
            foreach (var pair in files.Where(p => wanted.Contains(p.Key, StringComparer.OrdinalIgnoreCase)).ToArray())
            {
                try
                {
                    var g = await Read(pair.Key);
                    if (g.Node is not CPlugBitmap b || b.Decals == null) continue;
                    var decalPath = pair.Key;
                    var dg = g;
                    var d = b.Decals;
                    if (b.References.Decals?.File != null) {
                        decalPath = Canonical(g, pair.Key, b.References.Decals.File.FilePath);
                        dg = await Read(decalPath);
                        d = (CPlugBitmapDecals)dg.Node;
                    }
                    var modelPaths = new List<string>();
                    foreach (var reference in d.References.DecalModels)
                        modelPaths.Add(await Model(Canonical(dg, decalPath, reference.File.FilePath)));
                    datasets[pair.Key] = new { environment = env, source = decalPath, texture = pair.Key,
                        scale = new[] { b.DefaultTexCoordScale.X, b.DefaultTexCoordScale.Y },
                        rotation = b.DefaultTexCoordRotate, models = modelPaths,
                        sets = d.DecalSets.Select(set => set.Decals.Select(row => row.Select(r => Fields(r)).ToArray()).ToArray()).ToArray() };
                }
                catch (Exception e) { errors.Add(new { path = pair.Key, error = e.Message }); }
            }
        }
    }
    Print(new { environment = env, datasets = datasets.Count, models = models.Count, atlases = atlases.Count, errors = errors.Count });
}
File.WriteAllText(Path.Combine(output, "native-effects.json"), JsonSerializer.Serialize(new { datasets, models, atlases, errors }, new JsonSerializerOptions { WriteIndented = true }));
