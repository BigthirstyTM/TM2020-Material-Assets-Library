using System.Reflection;
using System.Text.Json;
using GBX.NET.PAK;
var cli=Assembly.GetEntryAssembly();
var flags=BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic;
var resolve=cli.GetType("GbxCLI.PakFileHashes").GetMethod("ResolvePath",flags);
var load=cli.GetType("GbxCLI.PakLoader").GetMethod("ParseAsync",flags);
var archives=new List<object>();var files=new List<object>();var errors=new List<object>();
foreach(var archive in Directory.GetFiles(Args[0]).Where(p=>p.EndsWith(".pak",StringComparison.OrdinalIgnoreCase)||p.EndsWith(".Pack.Gbx",StringComparison.OrdinalIgnoreCase)).OrderBy(p=>p)) {
 try {
 using var input=File.OpenRead(archive);
 var loading=(Task<(Pak Pak,bool HasKey)>)load.Invoke(null,new object[]{input,archive,System.Threading.CancellationToken.None}); var loaded=await loading;
 if(!loaded.HasKey&&loaded.Pak.IsHeaderPrivate){
 
 var keys=(Dictionary<string,string[]>)cli.GetType("GbxCLI.PakLoader").GetField("keys",flags).GetValue(null);
 foreach(var key in keys.Values.SelectMany(v=>v).Distinct()){
 try{var candidate=await Pak.ParseAsync(archive,Pak.ComputeKey(Convert.FromHexString(key)),KeyType.EncryptionKey);if(candidate.Files.Count>0){loaded=(candidate,true);break;}candidate.Dispose();}catch{}
 }
 if(!loaded.HasKey)throw new Exception("Archive key unavailable");
 }
 using var pak=loaded.Pak;
 int count=0,refs=0,materials=0;
 foreach(var pair in pak.Files) {
 var path=((string)resolve.Invoke(null,new object[]{pair.Key})).Replace('\\','/');
 if(pair.Value.Offset==uint.MaxValue){refs++;continue;}
 count++;if(path.EndsWith(".Material.Gbx",StringComparison.OrdinalIgnoreCase))materials++;
 files.Add(new{archive=Path.GetFileName(archive),path,bytes=pair.Value.UncompressedSize});
 }
 input.Position=0;var sha256=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(input)).ToLowerInvariant();
 archives.Add(new{archive=Path.GetFileName(archive),archiveBytes=input.Length,lastWriteUtc=File.GetLastWriteTimeUtc(archive),sha256,files=count,references=refs,materials});
 Print(new{archive=Path.GetFileName(archive),materials,files=count});
 }catch(Exception e){errors.Add(new{archive=Path.GetFileName(archive),error=e.Message});}
}
Directory.CreateDirectory(Args[1]);
File.WriteAllText(Path.Combine(Args[1],"fresh-pak-index.json"),JsonSerializer.Serialize(new{archives,files,errors},new JsonSerializerOptions{WriteIndented=true}));
Print(new{files=files.Count,errors=errors.Count});
if(errors.Count>0)throw new Exception("Incomplete PAK index; inspect errors");

