# Materiaalinstellingen voor de Materials Toolbox

Onderzocht op 3 december 2026 met de daadwerkelijk ge?nstalleerde Blendermania-addon en converter. Dit is een inventarisatie, geen nieuwe Toolbox-release. De oude inventarisatie van 29 november beschrijft een oudere addon en onderschat de huidige custom-material-route.

## Palet, itemkleur en materiaalkleur

Achioto's onderscheid klopt: het actieve palet is mapdata. Een geplaatst item kan een kleurkeuze/slot krijgen, dat de game via de materiaalgebonden ColorTable en het palet van de map verwerkt. Dat slot is plaatsingsdata; een standalone Item.Gbx bevat daarmee geen onafhankelijk palet per materiaal.

Een vaste RGB-kleur is een andere route. De converter schrijft `Color` als `TargetColor`. Dat werkt alleen waar de betreffende shader die parameter gebruikt. De kwastbadge betekent een native ColorTable-binding en garandeert geen TargetColor-ondersteuning. De Toolbox-preview mag daarom niet suggereren dat elke geselecteerde kwastkleur een vaste exportkleur wordt.

## Mogelijkheden en concrete Toolbox-functies

| Instelling | Huidige exportroute | Toepassing / grens |
| --- | --- | --- |
| Native materiaal kiezen | Materiaalreferentie `Link` | Bestaand spelmateriaal behouden, inclusief zijn shaders en textures. |
| Physics | `PhysicsId` override | Rijoppervlak instellen, bijvoorbeeld Ice of Asphalt. Botsingsmesh en contactsituatie moeten dit wel gebruiken. |
| Gameplay-effect | `GameplayId` override | Bijvoorbeeld Turbo. Niet hetzelfde als elke moderne effect-/triggerinstelling; richting en sterkte kunnen meshdata zijn. |
| Vaste kleur | `Color` ? `TargetColor` | Alleen ondersteunde shaderfamilies, zoals CustomIce; geen algemene kwastpalet-export. |
| UV-schaal | Bewerkte BaseMaterial-UV's in FBX | Bestaat al in Toolbox 0.4.6. Ook verschuiven en roteren zijn goede uitbreidingen. LightMap apart houden. |
| Projectietextuurschaal | Geen algemene huidige override | Mesh-UV's be?nvloeden geen volledig wereld-/positiegestuurde projectie. Shaderparameter-route afzonderlijk onderzoeken. |
| Eigen textures en materiaalmodel | Custom-material-config | Kleur-, normal-, emissie- en energytextures afhankelijk van model. Geen automatische export van een willekeurig Blender-nodegraph. |
| Emissiesterkte | `SelfIllumScale` | Ondersteunde custom modellen TDSNI, TDSNI_Night en TIAdd. Native linked shaders hebben niet automatisch dezelfde parameter. |
| Herhaling aan textuurranden | `TilingU` / `TilingV` | Wrap, Clamp, Mirror. Dit is adressering buiten 0..1, geen numerieke repeat multiplier. |
| Custom texture-animatie | `UvAnims` | Huidige addon beperkt dit tot TIAdd, SelfIllum, maximaal twee animaties. Scroll/flipbook, periode, GameTime/RaceTime. |
| Snelheid native geanimeerd materiaal | Geen algemene huidige route | Blender-previewklok aanpassen wijzigt de gameplay-/shaderlogica niet. Chrono en gameplaygestuurde flipbooks niet als vrije loop behandelen. |
| Vegetatie op native materialen | Geen density/location-veld op linked materiaal | Foliage Preview is Blender-preview. Voor exporteerbare precieze plaatsing: aparte geometrie/items/instances; geen bewezen automatische bakefunctie. |
| Eigen boom-/vegetatiemodel | Aparte VegetTree-config | Instancing, rotatie, schaalvariatie, LOD en bepaalde propagation-instellingen. Dit is niet het native gras van een gekozen materiaal instellen. |
| Roughness / alpha | Textures + ondersteund custom shadermodel | Geen universele export van de Principled Roughness/Alpha-slider. De addon vermeldt voor zijn roughness-slot zelf dat zichtbaar game-effect niet vastgesteld is. |

## Wat de huidige materiaalconfig daadwerkelijk bevat

De huidige Python `MaterialConfig` bevat:

- `Name`, `Type`, `Link`, `Color`, `PhysicsId`, `GameplayId`, `BaseTexture`, `Model`.
- `ColorImage`, `NormalImage`, `RoughnessImage` en `DiffuseBitmap`, `NormalBitmap`, `RoughnessBitmap`.
- `SelfIllumImage`, `EnergyImage`, `SelfIllumScale`, `TilingU`, `TilingV`, `UvAnims`.

Veldbestaan betekent niet dat elke combinatie wordt gebruikt. De configbuilder kiest aparte routes voor linked materialen, TextureSets en Custom Materials.

Custom modellen in de addon: TDSN (opaque), TDOSN (alpha test), TDOBSN (alpha blend), TDSNE (energy), TDSNI, TDSNI_Night en TIAdd. Textureslots verschillen per model. Externe custom textures vereisen volgens de builder DDS met volledige mipmaps onder Items; game-textures kunnen via een game-referentie worden gebruikt. Distributie en werking op een tweede installatie moeten per route worden gecontroleerd.

Een `UvAnimConfig` bevat `Layer`, `Type`, `Period`, `InputVal`, `SpeedU`, `SpeedV`, `FrameCount`, `FramesX`, `FramesY`. De actuele UI biedt scroll en flipbook en GameTime/RaceTime. Dit geeft geen willekeurige gameplay-events als animatiebron.

Er is daarnaast een aparte bitmapconversie met onder meer texture-coordinate scale/rotation/translation, bump/height, mipmapinstellingen en GrassId. Dat zijn instellingen voor eigen bitmap-assets, geen veilige algemene overrides voor de bestaande native materiaalreferenties. GrassId is op zichzelf geen bewijs van instelbare native grasdichtheid of plaatsing.

## Vier verse exports en onafhankelijke GBX-readback

Met converter SHA256 `ba0ee18dfe4178806e586a829e0721ec930191a235a0e4e41c2fc38919c12ddc`:

1. RoadTech met PhysicsId Ice en GameplayId Turbo: beide overrides teruggelezen als IDs 3 en 1.
2. CustomIce groen: `TargetColor`, Real3, `[0,1,0]` teruggelezen.
3. TIAdd met game-texturereferentie, SelfIllumScale 2.5, Clamp/Mirror en scrollperiode 2 seconden: texture, constante, adressering en UV-animatie teruggelezen.
4. RoadTech met extra ShaderConstants, TextureSizeInMeters=4, IsNatural en HidingGroup: extra velden genegeerd; defaults en lege constanten bleven staan.

Dit bewijst huidige converteroutput. Het bewijst geen nieuw waargenomen rijgedrag, glow, animatie of texture-packaging in de game. Lokale bewijsbestanden: `build/material-export-capabilities/conversion-results.json`, `readback.json`, `verification.json`.

## Stand van de echte gametest

Twee onderzoekskaarten met Classic/Green zijn in de editor geladen; per kaart waren alle 40 plaatsingen aan een itemmodel gekoppeld. Twintig screenshots zijn opgenomen. CustomIce reageerde zichtbaar op vaste groene/magenta constanten, dus de constante-route kan de game bereiken.

De eerste vergelijkingsfixture miste tangent/binormal-streams; verschillende native opaque shaders waren daardoor niet bruikbaar zichtbaar. De kwastmaterialen kunnen met deze fixture niet betrouwbaar worden beoordeeld. De herhaling met ongewijzigde verse convertergeometrie is voorbereid, maar niet uitgevoerd voordat de game werd afgesloten. Er is dus geen bewijs dat named constants de native palet-/maskerroute vervangen, en ook geen bewijs dat dat principieel onmogelijk is.

De tijdelijke runtimehelper is na afloop op schijf hersteld naar zijn oorspronkelijke bytes. De library-master en gepubliceerde addons zijn ongewijzigd. Offline edities blijven uitgesteld.

## Aanbevolen toevoegingen

1. **UV Transform:** scale uitbreiden met U/V offset, rotatie en eventueel afzonderlijke U/V repeat; live preview en Restore Original UV, export via echte mesh-UV's.
2. **Surface & Gameplay:** bestaande Blendermania-eigenschappen centraal bedienen, alleen geldige opties tonen, met uitleg over collision en effectrichting.
3. **Custom Material:** modelgerichte texturekeuze, alpha-modus via model, emissie en wrapping; rechtstreeks de bestaande Blendermania-properties gebruiken.
4. **Custom UV Animation:** alleen voor ondersteunde modellen, met dezelfde previewtijd als Blendermania en aparte exportinstellingen voor periode/scroll/atlas.
5. **Export Check:** tonen wat de converter daadwerkelijk meeneemt, ontbrekende textures/mips en ongeschikte kleuren melden, en previewwijzigingen expliciet herkennen.
6. **Foliage Geometry:** later een bewuste geometrie-/instance-exportworkflow onderzoeken voor eigen vegetatieplaatsing; niet presenteren als native materiaalparameter.

Een algemene paneelgroep met alle shaderconstants, native grass density of willekeurige kwast-RGB-export zou nu meer beloven dan de huidige exportketen kan waarmaken.
