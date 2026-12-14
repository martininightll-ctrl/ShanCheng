#include "SCImport.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/SkinnedAssetCommon.h"
#include "Animation/Skeleton.h"
#include "Materials/MaterialInterface.h"
#include "SkeletalMeshAttributes.h"
#include "SkinWeightsAttributesRef.h"
#include "BoneWeights.h"
#include "MeshDescription.h"
#include "StaticToSkeletalMeshConverter.h"

namespace SCBuild {
struct FCostumeVertex
{
    FVector3f P,N;
    FVector2f UV;
    uint8 R,G,B,A;
};
struct FSkinRecord
{
    uint16 Bones[4];
    float Weights[4];
};
static_assert(sizeof(FCostumeVertex)==36 && sizeof(FSkinRecord)==24);

static bool ReadGarment(FSite& Site,USkeletalMesh* Carrier,const FObj& Opt)
{
    const FString Name=Str(Opt,TEXT("name"));
    const FString Package=(Site.Scene==TEXT("CastRoom")?TEXT("/Game/SCStudy/SK_"):TEXT("/Game/ShanCheng/People/SK_"))+Name;
    const FString Stamp=Site.Cache/(Name+TEXT(".rig"));
    FString Hash=Str(Opt,TEXT("hash"))+TEXT("-skin04-")+Str(Opt,TEXT("skinHash"));
    const FValues* Motion=nullptr;
    if (Opt->TryGetArrayField(TEXT("expressions"),Motion))
    {
        for (const auto& Entry:*Motion) Hash+=Str(Entry->AsObject(),TEXT("sha"));
    }
    for (const auto& Entry:Opt->GetArrayField(TEXT("slots"))) Hash+=Str(Entry->AsObject(),TEXT("name"));
    const FValues* LodEntries=nullptr;
    if (Opt->TryGetArrayField(TEXT("lods"),LodEntries))
    {
        for (const auto& Entry:*LodEntries)
        {
            Hash+=Str(Entry->AsObject(),TEXT("hash"))+Str(Entry->AsObject(),TEXT("skinHash"));
            Hash+=FString::SanitizeFloat(Num(Entry->AsObject(),TEXT("size")));
        }
    }
    FString Stored;
    if (!Site.ForceMeshes && FFileHelper::LoadFileToString(Stored,*Stamp) && Stored==Hash && FPaths::FileExists(Filename(Package)))
    {
        return true;
    }
    const FReferenceSkeleton& Ref=Carrier->GetRefSkeleton();
    const FValues& BoneNames=Opt->GetArrayField(TEXT("bones"));
    if (Ref.GetRawBoneNum()!=BoneNames.Num()) return false;
    for (int32 I=0;I<BoneNames.Num();++I)
    {
        if (Ref.GetBoneName(I)!=FName(*BoneNames[I]->AsString()))
        {
            UE_LOG(LogSCImport,Error,TEXT("SC %s raw bone %d does not match this template"),*Name,I);
            return false;
        }
    }
    TArray<FSkeletalMaterial> Materials;
    auto ReadPart=[&](FMeshDescription& Desc,const FObj& Level,bool Full)
    {
    TArray<uint8> Data,Binds;
    if (!FFileHelper::LoadFileToArray(Data,*(Site.Root/Str(Level,TEXT("file")))) ||
        !FFileHelper::LoadFileToArray(Binds,*(Site.Root/Str(Level,TEXT("skin")))) ||
        Data.Num()<16 || FMemory::Memcmp(Data.GetData(),"SCM3",4)!=0) return false;
    const uint32* Header=reinterpret_cast<const uint32*>(Data.GetData());
    const uint32 NV=Header[1],NT=Header[2];
    const FValues& Slots=Level->GetArrayField(TEXT("slots"));
    if (NV<3 || NT<1 || Header[3]!=(uint32)Slots.Num() || int64(16)+36LL*NV+12LL*NT!=Data.Num() || int64(NV)*24!=Binds.Num()) return false;
    const FCostumeVertex* In=reinterpret_cast<const FCostumeVertex*>(Data.GetData()+16);
    const uint32* Tri=reinterpret_cast<const uint32*>(In+NV);
    const FSkinRecord* Skin=reinterpret_cast<const FSkinRecord*>(Binds.GetData());
    FSkeletalMeshAttributes Attr(Desc);
    Attr.Register();
    auto Positions=Attr.GetVertexPositions();
    auto Normals=Attr.GetVertexInstanceNormals();
    auto UVs=Attr.GetVertexInstanceUVs();
    auto RGBA=Attr.GetVertexInstanceColors();
    auto SlotKeys=Attr.GetPolygonGroupMaterialSlotNames();
    auto Weights=Attr.GetVertexSkinWeights();
    UVs.SetNumChannels(1);
    Desc.ReserveNewVertices(NV);
    Desc.ReserveNewVertexInstances(NV);
    Desc.ReserveNewTriangles(NT);
    Desc.ReserveNewEdges(NT*2);
    Desc.ReserveNewPolygons(NT);
    TArray<FVertexInstanceID> Corners;
    Corners.Reserve(NV);
    for (uint32 I=0;I<NV;++I)
    {
        FVertexID Id=Desc.CreateVertex();
        FVertexInstanceID VID=Desc.CreateVertexInstance(Id);
        Corners.Add(VID);
        const FCostumeVertex& V=In[I];
        Positions[Id]=V.P*100.f;
        Normals[VID]=V.N.GetSafeNormal(1.e-9f,FVector3f::UpVector);
        RGBA[VID]=FVector4f(V.R/255.f,V.G/255.f,V.B/255.f,V.A/255.f);
        UVs.Set(VID,0,V.UV);
        TArray<UE::AnimationCore::FBoneWeight,TInlineAllocator<4>> Influences;
        float Sum=0.f;
        for (int32 J=0;J<4;++J)
        {
            const float W=Skin[I].Weights[J];
            if (!(W>=0.f) || W>1.001f || Skin[I].Bones[J]>=Ref.GetRawBoneNum()) return false;
            if (W>=.00002f)
            {
                Influences.Emplace(Skin[I].Bones[J],W);
                Sum+=W;
            }
        }
        if (!FMath::IsNearlyEqual(Sum,1.f,.001f)) return false;
        Weights.Set(Id,MakeArrayView(Influences));
    }
    for (const auto& Entry:Slots)
    {
        const FObj S=Entry->AsObject();
        const FString MName=Str(S,TEXT("name"));
        UMaterialInterface* M=Site.Materials.FindRef(MName);
        if (!M) return false;
        const FPolygonGroupID G=Desc.CreatePolygonGroup();
        const FName Key(*MName);
        SlotKeys[G]=Key;
        if (Full) Materials.Emplace(M,Key,Key);
        const uint32 First=(uint32)Num(S,TEXT("first"));
        const uint32 End=First+(uint32)Num(S,TEXT("count"));
        if (End>NT) return false;
        for (uint32 I=First;I<End;++I)
        {
            const uint32* F=Tri+3*I;
            if (F[0]>=NV || F[1]>=NV || F[2]>=NV) return false;
            const FVector3f A=In[F[0]].P,B=In[F[1]].P,C=In[F[2]].P;
            if (FVector3f::CrossProduct(B-A,C-A).SizeSquared()<1.e-19f) continue;
            const FVertexInstanceID Face[3]={Corners[F[0]],Corners[F[2]],Corners[F[1]]};
            Desc.CreateTriangle(G,MakeArrayView(Face));
        }
    }
    if (Motion && Full)
    {
        struct FDelta {uint32 Index; FVector3f Move;};
        static_assert(sizeof(FDelta)==16);
        for (const auto& Entry:*Motion)
        {
            auto S=Entry->AsObject();
            const FName Channel(*Str(S,TEXT("key")));
            const int32 Len=(int32)Num(S,TEXT("count"));
            TArray<uint8> Raw;
            if (!FFileHelper::LoadFileToArray(Raw,*(Site.Root/Str(S,TEXT("file")))) || (int64)Raw.Num()!=int64(Len)*16) return false;
            const auto* Shape=reinterpret_cast<const FDelta*>(Raw.GetData());
            if (!Attr.RegisterMorphTargetAttribute(Channel,false)) return false;
            auto Values=Attr.GetVertexMorphPositionDelta(Channel);
            for (int32 I=0;I<Len;++I)
            {
                if (Shape[I].Index>=NV || Shape[I].Move.ContainsNaN()) return false;
                Values[FVertexID((int32)Shape[I].Index)]=Shape[I].Move*100.f;
            }
        }
    }
    return true;
    };
    const int32 PartCount=1+(LodEntries?LodEntries->Num():0);
    TArray<TUniquePtr<FMeshDescription>> MeshSources;
    TArray<const FMeshDescription*> Input;
    for (int32 Level=0;Level<PartCount;++Level)
    {
        auto Desc=MakeUnique<FMeshDescription>();
        if (!ReadPart(*Desc,Level==0?Opt:(*LodEntries)[Level-1]->AsObject(),Level==0)) return false;
        Input.Add(Desc.Get());
        MeshSources.Add(MoveTemp(Desc));
    }
    const int32 NV=Input[0]->Vertices().Num(),NT=Input[0]->Triangles().Num();
    USkeletalMesh* Mesh=MakeAsset<USkeletalMesh>(Package);
    FStaticToSkeletalMeshConverter::FInitializationParams Settings;
    Settings.Materials=Materials;
    Settings.bRecomputeNormals=false;
    Settings.bRecomputeTangents=true;
    if (!FStaticToSkeletalMeshConverter::InitializeSkeletalMeshFromMeshDescriptions(Mesh,MakeArrayView(Input),Ref,Settings))
    {
        UE_LOG(LogSCImport,Error,TEXT("SC rig conversion failed for %s"),*Name);
        return false;
    }
    Mesh->SetSkeleton(Carrier->GetSkeleton());
    Mesh->SetHasVertexColors(true);
    FlushBuild();
    if (Mesh->GetLODNum()!=PartCount)
    {
        UE_LOG(LogSCImport,Error,TEXT("SC %s built %d/%d LODs"),*Name,Mesh->GetLODNum(),PartCount);
        return false;
    }
    for (int32 Level=1;Level<PartCount;++Level)
    {
        auto* Info=Mesh->GetLODInfo(Level);
        Info->ScreenSize.Default=(float)Num((*LodEntries)[Level-1]->AsObject(),TEXT("size"));
        Info->LODHysteresis=.015f;
        UE_LOG(LogSCImport,Display,TEXT("SC %s LOD%d triangles %d threshold %.3f"),*Name,Level,Input[Level]->Triangles().Num(),Info->ScreenSize.Default);
    }
    if (Motion)
    {
        UE_LOG(LogSCImport,Display,TEXT("SC facial channels %s loaded %d of %d"),*Name,Mesh->GetMorphTargets().Num(),Motion->Num());
        if (Mesh->GetMorphTargets().Num()!=Motion->Num())
            UE_LOG(LogSCImport,Warning,TEXT("SC delayed facial channels on %s"),*Name);
    }
    if (!SaveAsset(Mesh)) return false;
    UE_LOG(LogSCImport,Display,TEXT("SC rig %s, %d verts, %d triangles, %d raw bones"),*Name,NV,NT,Ref.GetRawBoneNum());
    return FFileHelper::SaveStringToFile(Hash,*Stamp);
}
bool FSite::ImportHero()
{
    const FObj Data=Source->GetObjectField(TEXT("play"));
    const FValues* People=nullptr;
    if (!Data->TryGetArrayField(TEXT("people"),People)) return true;
    USkeletalMesh* Carrier=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
    if (!Carrier || !Carrier->GetSkeleton())
    {
        UE_LOG(LogSCImport,Error,TEXT("SC UE reference skeleton is missing"));
        return false;
    }
    for (const auto& Person:*People)
    {
        if (!ReadGarment(*this,Carrier,Person->AsObject()))
        {
            UE_LOG(LogSCImport,Error,TEXT("SC invalid mesh or skin stream for %s"),*Str(Person->AsObject(),TEXT("name")));
            return false;
        }
    }
    return true;
}
} 

