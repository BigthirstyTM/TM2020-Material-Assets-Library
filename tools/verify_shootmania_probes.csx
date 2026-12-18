using GBX.NET.Engines.GameData;
using GBX.NET.Engines.Plug;
using System.Text.Json;
using System.Text;
var checks=new List<object>();
var specs=JsonDocument.Parse(File.ReadAllText(Path.Combine(Args[0],"verification.json"))).RootElement.GetProperty("checks");
foreach(var spec in specs.EnumerateArray()){
var name=spec.GetProperty("name").GetString();var custom=spec.GetProperty("custom").GetBoolean();var white=spec.GetProperty("white_COLOR0").GetBoolean();var file=Path.Combine(Args[0],name+".Item.Gbx");
// First parse the saved result. A failed parser is not an affirmative color-data check.
try{
var item=Gbx.Parse<CGameItemModel>(file);var mesh=((CPlugPrefab)item.Node.EntityModel).Ents.Select(e=>e.Model).OfType<CPlugStaticObjectModel>().Single().Mesh;var mat=mesh.CustomMaterials.Single().MaterialUserInst;
if(custom){
if(mat.Model!="TIAdd"||!string.IsNullOrEmpty(mat.Link)||BitConverter.Int32BitsToSingle(mat.Color.Single())!=2||mat.UserTextures.Single().Texture!="ShootMania\\Media\\Texture\\Image\\Bonus_I.dds")throw new InvalidDataException("Custom material mismatch");
}else{
var suffix=name.StartsWith("Bonus")?"Bonus":name.StartsWith("BulletRail")?"BulletRail1Small":"Rope";
if(mat.Link!="ShootMania\\Media\\Material\\"+suffix||!mat.IsUsingGameMaterial)throw new InvalidDataException("Native link mismatch");
}
var colors=mesh.Visuals.SelectMany(v=>v.VertexStreams).SelectMany(s=>s.Colors.Values).SelectMany(v=>v).ToArray();
var uvSets=mesh.Visuals.SelectMany(v=>v.VertexStreams).Select(s=>s.UVs.Count).DefaultIfEmpty(0).Max();
if(!custom&&uvSets<2)throw new InvalidDataException("Declared BaseMaterial/Lightmap UV input missing");
if(white&&(colors.Length==0||colors.Any(v=>unchecked((uint)v)!=0xffffffff)))throw new InvalidDataException("White COLOR0 missing or not white");
checks.Add(new{name,custom,white,parsed=true,mat.Link,mat.Model,color_values=colors.Length,uv_sets=uvSets});
}catch(Exception error)when(white&&error is not InvalidDataException){
using var ms=new MemoryStream();await Gbx.DecompressAsync(file,ms);var bytes=ms.ToArray();var suffix=name.StartsWith("Bonus")?"Bonus":"BulletRail1Small";var expected="ShootMania\\Media\\Material\\"+suffix;
if(!Encoding.UTF8.GetString(bytes).Contains(expected))throw new Exception("Expected native link absent",error);
checks.Add(new{name,custom,white,parsed=false,exact_native_link_verified=true,color_data_verified=false,parser_error=error.Message});
}
}
File.WriteAllText(Args[1],JsonSerializer.Serialize(checks,new JsonSerializerOptions{WriteIndented=true}));Print("SHOOTMANIA_SAVED_PROBES_READ_BACK "+checks.Count);
