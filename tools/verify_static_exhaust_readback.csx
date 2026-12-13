using GBX.NET.Engines.GameData;
using GBX.NET.Engines.Plug;
using System.Text.Json;
var checks=new List<object>();
foreach(var suffix in new[]{"ExhaustFlame2","ExhaustNitro","ExhaustBoost"}){
var file=Path.Combine(Args[0],suffix+".Item.Gbx");var g=Gbx.Parse<CGameItemModel>(file);var mesh=((CPlugPrefab)g.Node.EntityModel).Ents.Select(e=>e.Model).OfType<CPlugStaticObjectModel>().Single().Mesh;var m=mesh.CustomMaterials.Single().MaterialUserInst;
if(m.Model!="TIAdd"||!string.IsNullOrEmpty(m.Link))throw new Exception("Unsafe native binding remains");
var anim=m.UvAnims.Single();if(anim.U01!="SelfIllum"||anim.U02!="TransSubTexture"||anim.U03!=.5f||anim.U05!="GameTime"||anim.U04!=1125968626319424UL)throw new Exception("Animation mismatch");
var scale=BitConverter.Int32BitsToSingle(m.Color.Single());if(scale!=(suffix=="ExhaustBoost"?3:5))throw new Exception("Scale mismatch");
var image="Vehicles\\Media\\Texture\\Image\\"+(suffix=="ExhaustFlame2"?"AnimFire_D.dds":suffix=="ExhaustNitro"?"AnimNitro_D.dds":"AnimBoost_D.dds");if(m.UserTextures.Single().Texture!=image)throw new Exception("Game texture mismatch");
checks.Add(new{suffix,model=m.Model,link=m.Link,image,scale,frames=64,framesX=16,framesY=4,period=anim.U03});
}
File.WriteAllText(Args[1],JsonSerializer.Serialize(checks,new JsonSerializerOptions{WriteIndented=true}));Print("STATIC_EXHAUST_GBX_READBACK_VERIFIED 3");
