#include "SCRiver.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/Texture2D.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "ImageUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "HAL/FileManager.h"

using namespace SCX;

FString FSCRiver::ExhibitFile() const
{
    if (!bAuto) return FPaths::ProjectSavedDir()/TEXT("Album/Vanso/Window.png");
    static const FString QA=FGuid::NewGuid().ToString(EGuidFormats::Digits);
    return FPaths::ProjectSavedDir()/TEXT("Automation")/(TEXT("Window_")+QA+TEXT(".png"));
}

void FSCRiver::RefreshExhibit()
{
    if (!Done.IsValidIndex(6) || Done[6]<3) return;
    auto* Print=Sets.FindRef(TEXT("Move_GalleryPrint"));
    if (!Print || !IFileManager::Get().FileExists(*ExhibitFile())) return;
    if (auto* Cover=FImageUtils::ImportFileAsTexture2D(ExhibitFile()))
    {
        if (auto* Sheet=Print->CreateDynamicMaterialInstance(0))
        {
            Keep.Add(Cover);Keep.Add(Sheet);
            Sheet->SetTextureParameterValue(TEXT("Pigment"),Cover);
            Sheet->SetScalarParameterValue(TEXT("Revealed"),1.f);
            UE_LOG(LogTemp,Display,TEXT("SC Window cover %d x %d"),Cover->GetSizeX(),Cover->GetSizeY());
        }
    }
}

bool FSCRiver::StartShopDialog(int32 Id)
{
    if (Id!=7 || !Stage(7) || !Folks.IsValidIndex(CookIndex)) return false;
    const Obj S=Stage(7);
    const FString Kind=Str(S,TEXT("kind"));
    if (Kind==TEXT("pitch"))
    {
        Speak(CookIndex,Child(S,TEXT("reply")),-2);
        return true;
    }
    if (Kind==TEXT("fitcam") || Kind==TEXT("checkcam"))
    {
        Speak(CookIndex,Child(S,TEXT("reply")),4);
        if (Kind==TEXT("fitcam"))
        {
            HandTime=.82f;
            Fire(1,TEXT("latch"),.38f);
            bTrialRequested=true;
        }
        Advance(7);
        return true;
    }
    return false;
}
void FSCRiver::BeginTrial()
{
    bTrialRequested=false;
    if (!Folks.IsValidIndex(CookIndex) || !Folks[CookIndex].Pawn) return;
    Hero->GetCharacterMovement()->StopMovementImmediately();
    TrialTime=0.f; bCut=true;
    Fire(1,TEXT("shutter"),.442f);
    Hint(TEXT("试拍中    临崖面坊"),TEXT("只拍操作台，杨师傅自己开关。    E    结束试拍"),5.846f);
    UE_LOG(LogTemp,Display,TEXT("SC Camera preview started"));
}
void FSCRiver::EndTrial()
{
    if (TrialTime<0.f) return;
    UE_LOG(LogTemp,Display,TEXT("SC Camera preview %.3f"),TrialTime);
    TrialTime=-1.f; bCut=true; RecenterTime=.37f;
    Fire(1,TEXT("shutter"),.39f,.911f);
    Hint(TEXT("试拍结束"),TEXT("跟杨师傅确认佩戴感受。"),3.f);
}

