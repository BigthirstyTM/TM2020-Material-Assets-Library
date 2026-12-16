// GBX.NET CLI 0.3.0 / GBX.NET 2.5.3. Arguments: Packs directory, output directory.
using System.Text.Json;
using System.Reflection;
using GBX.NET.PAK;
using GBX.NET.Engines.Plug;
var cli=Assembly.GetEntryAssembly();var flags=BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic;
var resolve=cli.GetType("GbxCLI.PakFileHashes").GetMethod("ResolvePath",flags);
var load=cli.GetType("GbxCLI.PakLoader").GetMethod("ParseAsync",flags);
var rows=new List<object>();var errors=new List<object>();var sourceFiles=new List<object>();
var output=Path.GetFullPath(Args[1]);Directory.CreateDirectory(output);
object ChunkFields(CPlugMaterialCustom m,uint id)=>id switch {
 0x0903A00F=>new{U01=m.VisibleMaxDist,U02=m.VisibleMinScreenHeight,U03=m.LightThroughRatioBounce,U04=m.DefineNats?.Select(d=>new{U01=d.Name,U02=d.Value}).ToArray()},
 0x0903A014=>new{U01=m.ConstantBuffers?.Select(b=>new{U01=(int)b.Stage,DataSize=b.ByteSize,b.IsDataAbsent,U02=b.Data}).ToArray()},
 0x0903A015=>new{U01=m.IndexCountPerVertex,U02=m.SubTextureNamePxz,U03=m.SubTextureNamePy,U04=m.SubTextureNamePyX2,U05=m.SubTextureNamePyH2},
 _=>null};
object vec(GBX.NET.Vec4 v)=>new[]{v.X,v.Y,v.Z,v.W};
object Pipeline(CPlugShaderPass.PipelineGpu p)=>p==null?null:new{file=p.References.FileGpu.File?.FilePath,
 constants=p.GpuLoadFxs?.Select(f=>new{name=f.Name.ToString(),kind=f.U02,f.RegistersPerElement,f.ElementCount,f.ValueIndex,
 values=p.FxValues?.Skip(Math.Max(f.ValueIndex,0)).Take(f.RegistersPerElement*f.ElementCount).Select(vec).ToArray()}).ToArray()};
foreach(var archive in Directory.GetFiles(Args[0]).Where(p=>p.EndsWith(".pak",StringComparison.OrdinalIgnoreCase)||p.EndsWith(".Pack.gbx",StringComparison.OrdinalIgnoreCase)).OrderBy(p=>p)){
 var env=Path.GetFileName(archive).Replace(".pak","");using(var input=File.OpenRead(archive)){
 var loading = (Task<(Pak Pak, bool HasKey)>)load.Invoke(null, new object[] { input, archive, System.Threading.CancellationToken.None }); var loaded = await loading;
 if(!loaded.HasKey && loaded.Pak.IsHeaderPrivate){
 var keys=(Dictionary<string,string[]>)cli.GetType("GbxCLI.PakLoader").GetField("keys",flags).GetValue(null);
 foreach(var key in keys.Values.SelectMany(v=>v).Distinct()){
 try{var candidate=await Pak.ParseAsync(archive,Pak.ComputeKey(Convert.FromHexString(key)),KeyType.EncryptionKey);if(candidate.Files.Count>0){loaded=(candidate,true);break;}candidate.Dispose();}catch{}
 }
 if(!loaded.HasKey)throw new Exception("Archive key unavailable: "+env);
 }
 using(var pak=loaded.Pak){
 var files=pak.Files.Where(p=>p.Value.Offset!=uint.MaxValue).ToDictionary(p=>((string)resolve.Invoke(null,new object[]{p.Key})).Replace('\\','/'),p=>p.Value,StringComparer.OrdinalIgnoreCase);
 PakFile Find(string path){
 if(files.TryGetValue(path,out var d))return d;
 var parts=path.Split('/');for(var n=parts.Length-1;n>=0;n--){var h=GBX.NET.Crypto.MD5.Compute136(string.Join("\\",parts.Skip(n)));var k=string.Join("/",parts.Take(n).Append(h));if(files.TryGetValue(k,out var f))return f;}
 return null;}
 var sources=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
 foreach(var pair in files){var path=pair.Key;
 bool selected=path.EndsWith(".Texture.Gbx",StringComparison.OrdinalIgnoreCase)||path.EndsWith(".TextureArray.Gbx",StringComparison.OrdinalIgnoreCase)||path.EndsWith(".ImageArray.Gbx",StringComparison.OrdinalIgnoreCase)||path.EndsWith(".Material.Gbx",StringComparison.OrdinalIgnoreCase)||path.EndsWith(".Shader.Gbx",StringComparison.OrdinalIgnoreCase);
 if(!selected)continue;
 try{var g=await pak.OpenGbxFileAsync(pair.Value);object details=null;
 if(g.Node is CPlugBitmap b)details=new{kind="bitmap",usage=b.Usage.ToString(),height=b.HeightInMeters,bump=b.BumpScaleFactor,bumpMip=b.BumpScaleMipLevel,scale=new[]{b.DefaultTexCoordScale.X,b.DefaultTexCoordScale.Y},translation=new[]{b.DefaultTexCoordTrans.X,b.DefaultTexCoordTrans.Y},rotation=b.DefaultTexCoordRotate,bitmapArray=b.References.BitmapArray.File?.FilePath,bitmapSelector=b.BitmapArrayElemName,image=b.References.Image.File?.FilePath,array=b.References.ImageArray.File?.FilePath,arraySuffix=b.ImageArraySuffix,imageLayers=b.ImageArrayFids?.Select(i=>i?.ToString()).ToArray(),namedRefs=b.EnumerateReferences().Where(r=>r.Value.File!=null).Select(r=>new{name=r.Key,file=r.Value.File.FilePath}).ToArray()};
 else if(g.Node is CPlugImageArray a)details=new{kind="imageArray",a.Folder,a.Folder_TextureDecals,a.MaskScale,layers=a.Layers};
 else if(g.Node is CPlugMaterial m)details=new{kind="material",shader=m.Shading?.MaterialModelFileName,surfaceId=m.SurfaceId.ToString(),surfaceIdValue=(int)m.SurfaceId,gameplayId=m.GameplayId.ToString(),defines=m.CustomMaterial?.DefineNats?.Select(d=>new{name=d.Name,value=d.Value}).ToArray(),
 vertex=m.CustomMaterial?.GpuFxs1?.Select(f=>new{name=f.U01,values=f.U03}).ToArray(),pixel=m.CustomMaterial?.GpuFxs2?.Select(f=>new{name=f.U01,values=f.U03}).ToArray(),
 slots=m.CustomMaterial?.Textures?.Select(t=>new{name=t.Name.ToString(),file=t.References.BitmapOrImage.File?.FilePath}).ToArray(),
 chunks=m.CustomMaterial?.Chunks.Where(c=>c.Id==0x0903A015||c.Id==0x0903A00F||c.Id==0x0903A014).Select(c=>new{id=c.Id,fields=ChunkFields(m.CustomMaterial,c.Id)}).ToArray()};
 else if(g.Node is CPlugShaderApply s)details=new{kind="shader",s.AlphaRef,s.IsDoubleSided,s.IsAlphaBlended,s.IsFrameAdditive,s.BlendSrc,s.BlendDst,
 addresses=s.BitmapAddresses?.Select(a=>new{name=a.Name.ToString(),file=a.References.Bitmap.File?.FilePath,generate=a.GenerateUV.ToString(),u=a.TexAddressU.ToString(),v=a.TexAddressV.ToString(),a.UseBitmapTcScale}).ToArray(),
 passes=s.Passes?.Select(p=>new{vertex=Pipeline(p.VertexPipeline),pixel=Pipeline(p.PixelPipeline)}).ToArray()};
 if(details==null)details=new{kind="other",nodeType=g.Node.GetType().Name};
 string sourceHash;using(var raw=pak.OpenFile(pair.Value,out _)){var payload=new byte[pair.Value.UncompressedSize];raw.ReadExactly(payload);sourceHash=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(payload)).ToLowerInvariant();}
 rows.Add(new{archive=env,path,sha256=sourceHash,hashBasis="Pak.OpenFile exactly UncompressedSize bytes",parser=typeof(Gbx).Assembly.FullName,details,ancestor=g.RefTable?.AncestorLevel,refs=g.RefTable?.Files.Select(f=>f.FilePath).ToArray()});
 foreach(var reference in g.RefTable?.Files??[]){var name=reference.FilePath.Replace('\\','/');if(name.EndsWith(".hlsl",StringComparison.OrdinalIgnoreCase))sources.Add(name);}
 }catch(Exception e){errors.Add(new{archive=env,path,error=e.Message});}}
 foreach(var name in sources){var f=Find(name);if(f==null){sourceFiles.Add(new{archive=env,path=name,available=false});continue;}
 var dest=Path.Combine(output,env,name.Replace('/',Path.DirectorySeparatorChar));Directory.CreateDirectory(Path.GetDirectoryName(dest));
 using(var stream=pak.OpenFile(f,out _)){var bytes=new byte[f.UncompressedSize];stream.ReadExactly(bytes);File.WriteAllBytes(dest,bytes);}sourceFiles.Add(new{archive=env,path=name,available=true});}
 }}Print(new{env,rows=rows.Count,errors=errors.Count});File.WriteAllText(Path.Combine(output,"resources.partial.json"),JsonSerializer.Serialize(new{rows,errors,sourceFiles},new JsonSerializerOptions{WriteIndented=true,IncludeFields=true}));}
File.WriteAllText(Path.Combine(output,"resources.json"),JsonSerializer.Serialize(new{rows,errors,sourceFiles},new JsonSerializerOptions{WriteIndented=true,IncludeFields=true}));




if(errors.Count>0)throw new Exception("Incomplete resource scan; inspect resources.json errors");


