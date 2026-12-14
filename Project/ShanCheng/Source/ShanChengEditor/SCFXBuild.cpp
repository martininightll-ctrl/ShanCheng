#include "SCImport.h"
#include "Materials/MaterialInterface.h"
#include "NiagaraSystem.h"
#include "NiagaraEmitterHandle.h"
#include "NiagaraSpriteRendererProperties.h"
#include "Stateless/NiagaraStatelessEmitter.h"
#include "Stateless/Modules/NiagaraStatelessModule_InitializeParticle.h"
#include "Stateless/Modules/NiagaraStatelessModule_AddVelocity.h"
#include "Stateless/Modules/NiagaraStatelessModule_ShapeLocation.h"
#include "Stateless/Modules/NiagaraStatelessModule_ScaleSpriteSize.h"
#include "Stateless/Modules/NiagaraStatelessModule_GravityForce.h"
#include "Misc/Parse.h"
#include "UObject/UnrealType.h"

namespace SCBuild
{
struct FJet
{
    const TCHAR* Name;
    const TCHAR* Material;
    float Rate,Lo,Hi;
    FVector2f Size;
    FVector3f Box,Slow,Fast;
    float Gravity;
    FLinearColor Color;
    bool Stretch=false;
};
static void TuneEmitter(UNiagaraStatelessEmitter* E,const FJet& J,UMaterialInterface* M)
{
    auto& S=E->GetNumSpawnInfos()>0 ? *E->GetSpawnInfoByIndex(0) : E->AddSpawnInfo();
    S.Type=J.Rate<0.f?ENiagaraStatelessSpawnInfoType::Burst:ENiagaraStatelessSpawnInfoType::Rate;
    S.bEnabled=true;
    S.Rate=FNiagaraDistributionRangeFloat(FMath::Max(J.Rate,1.f));
    S.Amount=FNiagaraDistributionRangeInt(FMath::Max(1,FMath::RoundToInt(-J.Rate)));
    for (int32 I=1;I<E->GetNumSpawnInfos();++I) E->GetSpawnInfoByIndex(I)->bEnabled=false;
    if (auto* P=FindFProperty<FStructProperty>(E->GetClass(),TEXT("FixedBounds")))
        *P->ContainerPtrToValuePtr<FBox>(E)=FBox(FVector(-3600.),FVector(3600.));
    for (auto* R:E->GetRenderers())
    {
        if (auto* Sprite=Cast<UNiagaraSpriteRendererProperties>(R))
        {
            Sprite->Material=M;
            Sprite->Alignment=J.Stretch?ENiagaraSpriteAlignment::VelocityAligned:ENiagaraSpriteAlignment::Unaligned;
            Sprite->PostEditChange();
        }
    }
    for (const auto& Item:E->GetModules())
    {
        UNiagaraStatelessModule* B=Item.Get();
        if (!B) continue;
        if (auto* Init=Cast<UNiagaraStatelessModule_InitializeParticle>(B))
        {
            Init->SetIsModuleEnabled(true);
            Init->LifetimeDistribution=FNiagaraDistributionRangeFloat(J.Lo,J.Hi);
            Init->ColorDistribution=FNiagaraDistributionColor(J.Color);
            Init->SpriteSizeDistribution=FNiagaraDistributionRangeVector2(J.Size);
            if (J.Stretch || FCString::Strcmp(J.Material,TEXT("Mist"))==0)
            {
                const bool Shower=FCString::Strcmp(J.Name,TEXT("Rain"))==0;
                auto& D=Init->SpriteSizeDistribution;
                D.Mode=ENiagaraDistributionMode::NonUniformRange;
                D.Min=J.Size*(Shower?FVector2f(.55f,.469f):FVector2f(.648f,.715f));
                D.Max=J.Size*(Shower?FVector2f(1.215f,1.16f):FVector2f(1.203f,1.131f));
                D.ChannelConstantsAndRanges=TArray<float>{D.Min.X,D.Min.Y,D.Max.X,D.Max.Y};
            }
            Init->SpriteRotationDistribution=J.Stretch?FNiagaraDistributionRangeFloat(0.f):FNiagaraDistributionRangeFloat(-178.f,178.f);
        }
        else if (auto* Scale=Cast<UNiagaraStatelessModule_ScaleSpriteSize>(B))
        {
            const bool Plume=FCString::Strcmp(J.Material,TEXT("Mist"))==0;
            Scale->SetIsModuleEnabled(Plume);
            if (Plume)
            {
                // Slowly dilate whilst losing density, like the water vapour over the vats.
                const bool Cooker=FCString::Strcmp(J.Name,TEXT("Steam"))==0;
                const FNiagaraDistributionFloat Profile=Cooker ?
                    FNiagaraDistributionFloat({.32f,.55f,.89f,1.13f,1.39f,1.67f}) :
                    FNiagaraDistributionFloat({.41f,.68f,1.f,1.17f,1.25f});
                auto& D=Scale->ScaleDistribution;
                D.Mode=Profile.Mode;
                D.ChannelConstantsAndRanges=Profile.ChannelConstantsAndRanges;
                D.ChannelCurves=Profile.ChannelCurves;
                D.Values.Reset();
                for (float X:Profile.Values) D.Values.Add(FVector2f(X,X));
            }
        }
        else if (auto* Shape=Cast<UNiagaraStatelessModule_ShapeLocation>(B))
        {
            Shape->SetIsModuleEnabled(true);
            Shape->ShapePrimitive=ENSM_ShapePrimitive::Box;
            Shape->BoxSize=FNiagaraDistributionRangeVector3(J.Box);
        }
        else if (auto* V=Cast<UNiagaraStatelessModule_AddVelocity>(B))
        {
            V->SetIsModuleEnabled(true);V->VelocityType=ENSM_VelocityType::Linear;
            V->LinearVelocityScale=FNiagaraDistributionRangeFloat(1.f);
            V->LinearVelocityDistribution.InitRange(J.Slow,J.Fast);
        }
        else if (auto* G=Cast<UNiagaraStatelessModule_GravityForce>(B))
        {
            G->SetIsModuleEnabled(J.Gravity!=0.f);
            G->GravityDistribution=FNiagaraDistributionRangeVector3(FVector3f(0,0,J.Gravity));
        }
        else
        {
            FString Class=B->GetClass()->GetName();
            if (Class.Contains(TEXT("ScaleColor")) || Class.Contains(TEXT("Drag")) || Class.Contains(TEXT("Noise")) || Class.Contains(TEXT("Wind")) ||
                Class.Contains(TEXT("Acceleration")) || Class.Contains(TEXT("ScaleSpriteSize")) || Class.Contains(TEXT("MeshRotation")))
                B->SetIsModuleEnabled(false);
        }
    }
    E->PostEditChange();
}
bool FSite::ImportFX()
{
    static const FJet Jets[]={
        {TEXT("Rain"), TEXT("Rain"),9266,.848f,1.113f,{1.072f,21.4f},{2380,2170,211},{-104,11,-1330},{-47,46,-984},-116,{.629f,.729f,.876f,.256f},true},
        {TEXT("Steam"),TEXT("Mist"),26,1.27f,1.97f,{39,61},{21,19,5},{-13,-10,41},{15,7,62},11,{1.121f,1.017f,.934f,.0372f}},
        {TEXT("Cascade"),TEXT("Mist"),53,1.79f,3.16f,{172,146},{670,219,85},{-63,-98,31},{68,34,146},-36,{.29f,.36f,.391f,.054f}},
        {TEXT("Whitewater"),TEXT("Spray"),254,.35f,1.24f,{6.1f,13},{394,74,33},{-187,-183,54},{167,116,494},-944,{.84f,.97f,1.f,.51f},true},
        {TEXT("Exhaust"),TEXT("Mist"),14,.67f,1.32f,{34,28},{10,12,4},{-139,-13,3},{-52,22,32},8,{.171f,.162f,.173f,.064f}},
        {TEXT("Tire"),TEXT("Spray"),425,.101f,.287f,{1.048f,3.46f},{21,27,5},{-535,-118,26},{-63,119,142},-722,{.631f,.664f,.692f,.211f},true},
        {TEXT("Wheels"),TEXT("Mist"),52,.219f,.526f,{58.7f,35.4f},{25,28,5},{-484,-68,18},{-86,78,103},-68,{.39f,.434f,.517f,.042f}},
        {TEXT("Bow"),TEXT("Spray"),197,.131f,.51f,{4.68f,8.81f},{113,53,13},{-516,-79,41},{-159,91,187},-878,{.54f,.58f,.607f,.63f},true},
        {TEXT("Spindrift"),TEXT("Mist"),83,.46f,1.78f,{123,61},{118,143,12},{-396,-118,4},{-211,106,42},-48,{.57f,.67f,.701f,.065f}},
        {TEXT("Asphalt"),TEXT("Spray"),1149,.04f,.183f,{.71f,1.481f},{992,577,2},{-34,-42,38},{31,42,89},-978,{1.68f,1.59f,1.51f,.595f},true},
        {TEXT("Puddle"),TEXT("Spray"),-19,.115f,.313f,{.84f,2.83f},{14,7,2},{-109,-96,36},{143,98,152},-954,{1.14f,1.31f,1.60f,.713f},true},
        {TEXT("Contact"),TEXT("Rain"),-76,.18f,.73f,{1.6f,14},{14,14,7},{-642,-312,26},{636,364,416},-793,{5.1f,1.67f,.24f,.92f},true},
        {TEXT("IonTrail"),TEXT("Spray"),348,.038f,.146f,{.718f,4.23f},{4,4,3},{-34,-27,-683},{31,26,-429},-217,{.344f,1.592f,2.407f,.799f},true},
        {TEXT("Downwash"),TEXT("Mist"),85,.17f,.448f,{41,26},{15,15,5},{-284,-260,15},{288,260,77},-36,{.645f,.624f,.573f,.0537f}},
        {TEXT("WashWet"),TEXT("Spray"),271,.088f,.361f,{1.149f,3.76f},{25,25,4},{-343,-328,68},{347,343,159},-972,{.725f,.994f,1.13f,.481f},true},
        {TEXT("Grit"),TEXT("Mist"),-22,.59f,1.86f,{79,73},{36,44,40},{-153,-119,6},{139,82,112},-25,{.145f,.109f,.086f,.124f}},
        {TEXT("Fall"),TEXT("Spray"),791,1.1f,1.88f,{7.5f,97},{460,51,45},{-51,-240,-210},{58,-67,-134},-928,{.82f,.92f,.99f,.54f},true}
    };
    for (const FJet& J:Jets)
    {
        UMaterialInterface* Mat=Materials.FindRef(J.Material);
        if (!Mat) continue;
        const FString Package=FString(TEXT("/Game/ShanCheng/FX/NS_"))+J.Name;
        if (!ForceMats && !FParse::Param(*Flags,TEXT("RebuildFX")) && FPaths::FileExists(Filename(Package))) continue;
        const TCHAR* SourceSystem=J.Rate<0 ?
            TEXT("/Niagara/DefaultAssets/Templates/Systems/DirectionalBurstLightweight.DirectionalBurstLightweight"):
            TEXT("/Niagara/DefaultAssets/Templates/Systems/FountainLightweight.FountainLightweight");
        UNiagaraSystem* Template=LoadObject<UNiagaraSystem>(nullptr,SourceSystem);
        if (!Template) return false;
        UPackage* P=CreatePackage(*Package);P->FullyLoad();
        UNiagaraSystem* System=DuplicateObject<UNiagaraSystem>(Template,P,FName(*FPackageName::GetLongPackageAssetName(Package)));
        System->SetFlags(RF_Public|RF_Standalone|RF_Transactional);
        System->SetFixedBounds(FBox(FVector(-3860.),FVector(3860.)));
        if (FBoolProperty* B=FindFProperty<FBoolProperty>(System->GetClass(),TEXT("bFixedBounds"))) B->SetPropertyValue_InContainer(System,true);
        int32 Count=0;
        for (auto& Handle:System->GetEmitterHandles())
        {
            if (auto* E=Handle.GetStatelessEmitter())
            {
                TuneEmitter(E,J,Mat);
                UE_LOG(LogSCImport,Display,TEXT("SC FX %s renderers=%d modules=%d"),J.Name,E->GetRenderers().Num(),E->GetModules().Num());
                ++Count;
            }
        }
        if (!Count) {UE_LOG(LogSCImport,Error,TEXT("SC System %s missing lightweight emitter"),J.Name);return false;}
        System->PostEditChange();
        System->RequestCompile(true);
        System->WaitForCompilationComplete(false,false);
        if (!SaveAsset(System)) return false;
    }
    return true;
}
}

