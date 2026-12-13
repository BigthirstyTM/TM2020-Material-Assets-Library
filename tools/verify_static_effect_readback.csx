using GBX.NET.Engines.GameData;
using GBX.NET.Engines.Plug;
using System.Text.Json;
var checks=new List<object>();var specs=JsonDocument.Parse(File.ReadAllText(Args[2])).RootElement.GetProperty("materials");
foreach(var sp in specs.EnumerateArray()){
var suffix=sp.GetProperty("suffix").GetString();var g=Gbx.Parse<CGameItemModel>(Path.Combine(Args[0],suffix+".Item.Gbx"));var mesh=((CPlugPrefab)g.Node.EntityModel).Ents.Select(e=>e.Model).OfType<CPlugStaticObjectModel>().Single().Mesh;var m=mesh.CustomMaterials.Single().MaterialUserInst;
if(m.Model!="TIAdd"||!string.IsNullOrEmpty(m.Link))throw new Exception("Native binding remains: "+suffix);
var animated=sp.GetProperty("frames").GetInt32()>0;var anims=m.UvAnims?.ToArray();
if((anims?.Length??0)!=(animated?1:0))throw new Exception("Animation count mismatch: "+suffix);
if(animated){var anim=anims.Single();if(anim.U01!="SelfIllum"||anim.U02!="TransSubTexture"||Math.Abs(anim.U03-sp.GetProperty("period").GetSingle())>1e-6||anim.U05!="GameTime"||anim.U04!=1125968626319424UL)throw new Exception("Animation mismatch: "+suffix);}
var scale=BitConverter.Int32BitsToSingle(m.Color.Single());if(Math.Abs(scale-sp.GetProperty("scale").GetSingle())>1e-5)throw new Exception("Scale mismatch: "+suffix);
var image=sp.GetProperty("image").GetString().Replace('/','\\');if(m.UserTextures.Single().Texture!=image)throw new Exception("Texture mismatch: "+suffix);
checks.Add(new{suffix,model=m.Model,link=m.Link,image,scale,animated,period=sp.GetProperty("period").GetSingle()});
}
File.WriteAllText(Args[1],JsonSerializer.Serialize(checks,new JsonSerializerOptions{WriteIndented=true}));Print("STATIC_EFFECT_GBX_READBACK_VERIFIED "+checks.Count);
