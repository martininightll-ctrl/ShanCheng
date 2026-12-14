#pragma once
#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "UObject/Package.h"

class UMaterialParameterCollection;
class UMaterialInterface;
class UMaterial;
class UTexture2D;
class UStaticMesh;
class UWorld;
class UStaticMeshComponent;

DECLARE_LOG_CATEGORY_EXTERN(LogSCImport,Log,All);

namespace SCBuild {
using FObj = TSharedPtr<FJsonObject>;
using FValues = TArray<TSharedPtr<FJsonValue>>;

inline FString Str(const FObj& Obj,const TCHAR* Key,const FString& Fallback=FString())
{
    FString S;
    return Obj->TryGetStringField(Key,S) ? S : Fallback;
}
inline float Num(const FObj& Obj,const TCHAR* Key,float Fallback=0.f)
{
    double V=0;
    return Obj->TryGetNumberField(Key,V) ? (float)V : Fallback;
}
inline bool Flag(const FObj& Obj,const TCHAR* Key,bool Fallback=false)
{
    bool B=false;
    return Obj->TryGetBoolField(Key,B) ? B : Fallback;
}
inline FVector V3(const FValues& V, int32 First=0, double Scale=100.)
{
    return FVector(V[First]->AsNumber(),V[First+1]->AsNumber(),V[First+2]->AsNumber())*Scale;
}
inline FTransform Xform(const FValues& V)
{
    return FTransform(FRotator(V[4]->AsNumber(),V[3]->AsNumber(),V[5]->AsNumber()),V3(V),V3(V,6,1.));
}
inline FString AssetPath(const FString& Package)
{
    return Package+TEXT(".")+FPackageName::GetLongPackageAssetName(Package);
}
inline FString Filename(const FString& Package)
{
    return FPackageName::LongPackageNameToFilename(Package,FPackageName::GetAssetPackageExtension());
}
template<typename T> T* Existing(const FString& Package)
{
    if (!FPaths::FileExists(Filename(Package))) return nullptr;
    return LoadObject<T>(nullptr,*AssetPath(Package));
}
template<typename T> T* MakeAsset(const FString& Package)
{
    UPackage* P=CreatePackage(*Package);
    P->FullyLoad();
    return NewObject<T>(P,FName(*FPackageName::GetLongPackageAssetName(Package)),RF_Public|RF_Standalone|RF_Transactional);
}
bool SaveAsset(UObject* Obj);
void FlushBuild();

struct FSite
{
    FString Root,Scene,Flags,Cache;
    FObj Source;
    UWorld* World=nullptr;
    UMaterialParameterCollection* Weather=nullptr;
    TMap<FString,UTexture2D*> Textures;
    TMap<FString,UMaterial*> Masters;
    TMap<FString,UMaterialInterface*> Materials;
    TMap<FString,UStaticMesh*> Geometry;
    bool ForceMeshes=false,ForceMats=false,ForceImages=false;
    bool Execute();
    bool InitMaterials();
    bool InitCollection();
    UTexture2D* GetTexture(const FString& Path,int32 Mode,bool Flip=false,bool IsUI=false);
    UMaterial* GetMaster(const FObj& Opt,UTexture2D* C,UTexture2D* N,UTexture2D* A);
    UMaterialInterface* GetInstance(const FObj& Spec);
    UStaticMesh* BuildMesh(const FObj& Spec);
    bool AddLandscape();
    bool AddGeometry(const FObj& Spec);
    bool AddCollisions();
    bool WriteGameConfig();
    bool ImportAudio();
    bool ImportFX();
    bool ImportHero();
    bool CreateLevel();
};
}

