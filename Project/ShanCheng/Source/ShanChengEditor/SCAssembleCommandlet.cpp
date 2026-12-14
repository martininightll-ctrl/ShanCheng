#include "SCAssembleCommandlet.h"
#include "SCImport.h"
#include "AssetCompilingManager.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "ImageUtils.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceConstant.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonWriter.h"
#include "HAL/FileManager.h"
#include "Misc/Parse.h"
#include "UObject/SavePackage.h"

DEFINE_LOG_CATEGORY(LogSCImport);

USCAssembleCommandlet::USCAssembleCommandlet()
{
    IsClient=false;
    IsServer=false;
    IsEditor=true;
    LogToConsole=true;
    ShowErrorCount=true;
}

int32 USCAssembleCommandlet::Main(const FString& Params)
{
    SCBuild::FSite Site;
    Site.Root=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("../../"));
    FPaths::CollapseRelativeDirectories(Site.Root);
    Site.Scene=TEXT("hyc");
    FParse::Value(*Params,TEXT("Scene="),Site.Scene);
    Site.Flags=Params;
    Site.Cache=Site.Root/TEXT("Cache/Import")/(Site.Scene==TEXT("CastRoom")?FString(TEXT("hyc")):Site.Scene);
    IFileManager::Get().MakeDirectory(*Site.Cache,true);
    Site.ForceMeshes=FParse::Param(*Params,TEXT("RebuildMeshes"));
    Site.ForceMats=FParse::Param(*Params,TEXT("RebuildMaterials"));
    Site.ForceImages=FParse::Param(*Params,TEXT("RebuildTextures"));
    UE_LOG(LogSCImport,Display,TEXT("SC Assemble %s (%s)"),*Site.Scene,*Site.Root);
    if (FParse::Param(*Params,TEXT("PaintStudy")))
    {
        const FString Body(TEXT("/Game/Vehicles/SportsCar/Materials/Textures/T_SportsCar_Body_"));
        for (const TCHAR* Field:{TEXT("D"),TEXT("BotN"),TEXT("MRA")})
        {
            auto* Tex=LoadObject<UTexture2D>(nullptr,*(Body+Field));
            if (!Tex) return 2;
            FImage Image;
            if (!Tex->Source.GetMipImage(Image,0)) return 3;
            FString Target=Site.Root/TEXT("Cache/Coachwork")/(FString(Field)+TEXT(".png"));
            if (!FImageUtils::SaveImageByExtension(*Target,Image)) return 4;
            UE_LOG(LogSCImport,Display,TEXT("SC Coupe input %s %dx%d mode=%d srgb=%d"),Field,Image.SizeX,Image.SizeY,int32(Tex->CompressionSettings),int32(Tex->SRGB));
        }
        auto* MI=LoadObject<UMaterialInstanceConstant>(nullptr,TEXT("/Game/Vehicles/SportsCar/Materials/MI_SportsCarBody"));
        if (MI)
        {
            UE_LOG(LogSCImport,Display,TEXT("SC Finish %s"),*GetNameSafe(MI->GetMaterial()));
            for (const auto& Value:MI->ScalarParameterValues)
                UE_LOG(LogSCImport,Display,TEXT("SC Finish %s %.6f"),*Value.ParameterInfo.Name.ToString(),Value.ParameterValue);
            for (const auto& Value:MI->VectorParameterValues)
                UE_LOG(LogSCImport,Display,TEXT("SC Finish %s %s"),*Value.ParameterInfo.Name.ToString(),*Value.ParameterValue.ToString());
        }
        return 0;
    }
    return Site.Execute() ? 0 : 1;
}

namespace SCBuild {
bool SaveAsset(UObject* Obj)
{
    if (!Obj) return false;
    UPackage* P=Obj->GetOutermost();
    FString File=Filename(P->GetName());
    IFileManager::Get().MakeDirectory(*FPaths::GetPath(File),true);
    if (!FPaths::FileExists(File)) FAssetRegistryModule::AssetCreated(Obj);
    P->MarkPackageDirty();
    FSavePackageArgs Args;
    Args.TopLevelFlags=RF_Public|RF_Standalone;
    Args.SaveFlags=SAVE_NoError;
    if (!UPackage::SavePackage(P,Obj,*File,Args))
    {
        UE_LOG(LogSCImport,Error,TEXT("Failed to save %s"),*File);
        return false;
    }
    return true;
}
void FlushBuild()
{
    FAssetCompilingManager::Get().FinishAllCompilation();
    UPackage::WaitForAsyncFileWrites();
}
bool FSite::ImportAudio()
{
    // SCData is staged as UFS. Validate the stream headers here without starting an audio device on build machines.
    const FString Album=FPaths::ProjectContentDir()/TEXT("SCData/Audio");
    TArray<FString> Files;
    IFileManager::Get().FindFiles(Files,*(Album/TEXT("*.scpcm")),true,false);
    for (const auto& Name:Files)
    {
        TUniquePtr<FArchive> R(IFileManager::Get().CreateFileReader(*(Album/Name)));
        if (!R || R->TotalSize()<=16) return false;
        uint32 Magic=0,Rate=0,Channels=0,Bytes=0;
        *R<<Magic<<Rate<<Channels<<Bytes;
        if (Magic!=0x36314353 || Rate!=24000 || Channels<1 || Channels>2 || Bytes+16!=R->TotalSize())
        {
            UE_LOG(LogSCImport,Error,TEXT("SC damaged PCM clip %s"),*Name);return false;
        }
    }
    UE_LOG(LogSCImport,Display,TEXT("SC Validated %d audio clips"),Files.Num());
    return Files.Num()>=58 || !Source->GetObjectField(TEXT("play"))->HasField(TEXT("jobs"));
}
bool FSite::WriteGameConfig()
{
    const FString ConfigDir=FPaths::ProjectContentDir()/TEXT("SCData");
    IFileManager::Get().MakeDirectory(*ConfigDir,true);
    FObj Data=MakeShared<FJsonObject>();
    for (const TCHAR* Name : {TEXT("lights"),TEXT("cameras"),TEXT("traffic"),TEXT("effects"),TEXT("play")})
    {
        if (Source->HasField(Name)) Data->SetField(Name,Source->TryGetField(Name));
    }
    FString Output;
    auto Writer=TJsonWriterFactory<TCHAR,TCondensedJsonPrintPolicy<TCHAR>>::Create(&Output);
    if (!FJsonSerializer::Serialize(Data.ToSharedRef(),Writer)) return false;
    return FFileHelper::SaveStringToFile(Output,*(ConfigDir/TEXT("Hongyadong.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}
bool FSite::Execute()
{
    FString Json;
    const FString File=Root/TEXT("Assets/Derived")/Scene/TEXT("manifest.json");
    if (!FFileHelper::LoadFileToString(Json,*File) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json),Source) ||
        !Source.IsValid() || Str(Source,TEXT("format"))!=TEXT("SCM3"))
    {
        UE_LOG(LogSCImport,Error,TEXT("Cannot read %s"),*File);
        return false;
    }
    Json.Reset();
    if (Scene==TEXT("CastRoom"))
    {
        if (!InitMaterials()) return false;
        FlushBuild();
        if (!ImportHero()) return false;
        FlushBuild();
        return true;
    }
    if (!InitMaterials() || !WriteGameConfig()) return false;
    FlushBuild();
    if (FParse::Param(*Flags,TEXT("MaterialsOnly"))) return true;
    if (!FParse::Param(*Flags,TEXT("NoFX")) && !ImportFX()) return false;
    if (FParse::Param(*Flags,TEXT("FXOnly"))) return true;
    if (!ImportAudio() || !ImportHero()) return false;
    const FValues& Shapes=Source->GetArrayField(TEXT("meshes"));
    int32 Id=0;
    for (const auto& Shape : Shapes)
    {
        FObj S=Shape->AsObject();
        const FString Name=Str(S,TEXT("name"));
        UE_LOG(LogSCImport,Display,TEXT("SC Mesh %d/%d %s"),++Id,Shapes.Num(),*Name);
        UStaticMesh* Mesh=BuildMesh(S);
        if (!Mesh)
        {
            UE_LOG(LogSCImport,Error,TEXT("Cannot build %s"),*Name);
            return false;
        }
        Geometry.Add(Name,Mesh);
        if (Id%12==0) FlushBuild();
    }
    FlushBuild();
    if (!FParse::Param(*Flags,TEXT("AssetsOnly")) && !CreateLevel()) return false;
    FlushBuild();
    UE_LOG(LogSCImport,Display,TEXT("SC Assemble complete. %d meshes, %d materials, %d textures"),Geometry.Num(),Materials.Num(),Textures.Num());
    return true;
}
}

