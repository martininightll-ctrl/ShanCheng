#include "SCImport.h"
#include "Engine/StaticMesh.h"
#include "MaterialShared.h"
#include "Materials/MaterialInterface.h"
#include "MeshDescription.h"
#include "StaticMeshAttributes.h"
#include "PhysicsEngine/BodySetup.h"
#include "Engine/CollisionProfile.h"
#include "StaticMeshCompiler.h"
#include "Misc/SecureHash.h"

namespace SCBuild {
struct FSiteVertex
{
    float X,Y,Z,NX,NY,NZ,U,V;
    uint8 R,G,B,A;
};
static_assert(sizeof(FSiteVertex)==36);

UStaticMesh* FSite::BuildMesh(const FObj& Spec)
{
    const FString Name=Str(Spec,TEXT("name"));
    const FString Package=TEXT("/Game/ShanCheng/Geometry/")+Str(Spec,TEXT("group"))+TEXT("/SM_")+Name;
    const bool Nanite=Flag(Spec,TEXT("nanite"));
    const bool Collision=Flag(Spec,TEXT("collision"));
    const bool GI=Flag(Spec,TEXT("gi"));
    const FValues& Slots=Spec->GetArrayField(TEXT("slots"));
    const FString Stamp=Cache/(Name+TEXT(".mesh"));
    FString Hash=Str(Spec,TEXT("hash"))+FString::Printf(TEXT("-v6-%d%d%d-"),Nanite,Collision,GI);
    for (const auto& Entry : Slots) Hash+=TEXT(":")+Str(Entry->AsObject(),TEXT("name"));
    const bool Crown=Str(Spec,TEXT("group"))==TEXT("Foliage") &&
        (Name.StartsWith(TEXT("Tree_")) || Name.StartsWith(TEXT("Scan_bush_")));
    if (Crown) Hash+=TEXT("-LeafArea01");
    FString SavedHash;
    if (!ForceMeshes && FFileHelper::LoadFileToString(SavedHash,*Stamp) && SavedHash==Hash)
    {
        if (UStaticMesh* Previous=Existing<UStaticMesh>(Package)) return Previous;
    }
    const FString File=Root/Str(Spec,TEXT("file"));
    TArray<uint8> Binary;
    if (!FFileHelper::LoadFileToArray(Binary,*File) || Binary.Num()<16 || FMemory::Memcmp(Binary.GetData(),"SCM3",4)!=0) return nullptr;
    const uint32* Header=reinterpret_cast<const uint32*>(Binary.GetData());
    const uint32 NV=Header[1],NT=Header[2];
    if (!NV || !NT || Header[3]!=(uint32)Slots.Num() || int64(16)+int64(NV)*36+int64(NT)*12!=Binary.Num()) return nullptr;
    const FSiteVertex* Input=reinterpret_cast<const FSiteVertex*>(Binary.GetData()+16);
    const uint32* Indices=reinterpret_cast<const uint32*>(Input+NV);
    UStaticMesh* Obj=MakeAsset<UStaticMesh>(Package);
    Obj->InitResources();
    Obj->SetLightingGuid();
    Obj->MarkAsNotHavingNavigationData();
    const FString GroupName=Str(Spec,TEXT("group"));
    const bool Built=GroupName==TEXT("Hongyadong") || GroupName==TEXT("Public") || GroupName==TEXT("Tunnel") || GroupName==TEXT("Quay");
    Obj->bSupportRayTracing=GI;
    Obj->GetNaniteSettings().bEnabled=Nanite;
    if (Nanite)
    {
        Obj->GetNaniteSettings().FallbackRelativeError=Collision ? 0.f : Built ? .24f : .65f;
        // Disjoint scanned leaves disappear early on ordinary decimation.
        if (Crown) Obj->GetNaniteSettings().ShapePreservation=ENaniteShapePreservation::PreserveArea;
        Obj->GetNaniteSettings().bExplicitTangents=false;
    }
    FStaticMeshSourceModel& Model=Obj->AddSourceModel();
    FMeshBuildSettings& Build=Model.BuildSettings;
    Build.bRecomputeNormals=false;
    Build.bRecomputeTangents=true;
    Build.bUseMikkTSpace=true;
    Build.bRemoveDegenerates=true;
    Build.bGenerateLightmapUVs=false;
    Build.bUseFullPrecisionUVs=true;
    Build.bBuildReversedIndexBuffer=false;
    Build.bUseHighPrecisionTangentBasis=true;
    Build.MaxLumenMeshCards=GI ? (Built ? 36 : NT>1800 ? 18 : 12) : 0;
    Build.DistanceFieldResolutionScale=GI ? (Built ? 1.2f : NT>30000 ? 0.7f : 0.9f) : 0.f;
    FMeshDescription Desc;
    FStaticMeshAttributes Attributes(Desc);
    Attributes.Register();
    auto Positions=Attributes.GetVertexPositions();
    auto Normals=Attributes.GetVertexInstanceNormals();
    auto UV=Attributes.GetVertexInstanceUVs();
    auto Colors=Attributes.GetVertexInstanceColors();
    auto SlotNames=Attributes.GetPolygonGroupMaterialSlotNames();
    UV.SetNumChannels(1);
    Desc.ReserveNewVertices(NV);
    Desc.ReserveNewVertexInstances(NV);
    Desc.ReserveNewEdges(NT*2);
    Desc.ReserveNewTriangles(NT);
    Desc.ReserveNewPolygons(NT);
    Desc.ReserveNewPolygonGroups(Slots.Num());
    TArray<FVertexInstanceID> Corners;
    Corners.Reserve(NV);
    for (uint32 I=0;I<NV;++I)
    {
        const FSiteVertex& V=Input[I];
        FVertexID Point=Desc.CreateVertex();
        FVertexInstanceID Corner=Desc.CreateVertexInstance(Point);
        Corners.Add(Corner);
        Positions[Point]=FVector3f(V.X,V.Y,V.Z)*100.f;
        Normals[Corner]=FVector3f(V.NX,V.NY,V.NZ).GetSafeNormal(1.e-8f,FVector3f::UpVector);
        UV.Set(Corner,0,FVector2f(V.U,V.V));
        // Keep all eight bits of sRGB precision for lacquered timber and night windows.
        // The common material converts these color channels to linear at shading time.
        Colors[Corner]=FVector4f(FLinearColor::FromSRGBColor(FColor(V.R,V.G,V.B,V.A)));
    }
    Desc.SuspendPolygonGroupIndexing();
    Desc.SuspendVertexInstanceIndexing();
    Desc.SuspendEdgeIndexing();
    for (const auto& Entry : Slots)
    {
        FObj Slot=Entry->AsObject();
        const FString MaterialName=Str(Slot,TEXT("name"));
        UMaterialInterface* Mat=Materials.FindRef(MaterialName);
        if (!Mat)
        {
            UE_LOG(LogSCImport,Error,TEXT("Unknown material %s"),*MaterialName);
            return nullptr;
        }
        const FName SlotName(*MaterialName);
        Obj->GetStaticMaterials().Add(FStaticMaterial(Mat,SlotName,SlotName));
        const FPolygonGroupID Group=Desc.CreatePolygonGroup();
        SlotNames[Group]=SlotName;
        const uint32 First=(uint32)Num(Slot,TEXT("first")),End=First+(uint32)Num(Slot,TEXT("count"));
        if (End>NT) return nullptr;
        for (uint32 T=First;T<End;++T)
        {
            const uint32* Tri=Indices+T*3;
            if (Tri[0]>=NV || Tri[1]>=NV || Tri[2]>=NV) return nullptr;
            if (Tri[0]==Tri[1] || Tri[1]==Tri[2] || Tri[0]==Tri[2]) continue;
            // SCM uses cross(B-A,C-A). UE builds the geometric normal with the opposite cross.
            const FVertexInstanceID Face[3]={Corners[Tri[0]],Corners[Tri[2]],Corners[Tri[1]]};
            Desc.CreateTriangle(Group,MakeArrayView(Face));
        }
    }
    Desc.ResumeEdgeIndexing();
    Desc.ResumeVertexInstanceIndexing();
    Desc.ResumePolygonGroupIndexing();
    Corners.Empty();
    Binary.Empty();
    Obj->CreateMeshDescription(0,MoveTemp(Desc));
    Obj->CommitMeshDescription(0);
    Obj->CreateBodySetup();
    UBodySetup* Body=Obj->GetBodySetup();
    if (Body)
    {
        Body->bDoubleSidedGeometry=Collision;
        Body->CollisionTraceFlag=Collision ? CTF_UseComplexAsSimple : CTF_UseSimpleAsComplex;
        Body->DefaultInstance.SetCollisionProfileName(Collision ? UCollisionProfile::BlockAll_ProfileName : UCollisionProfile::NoCollision_ProfileName);
    }
    TArray<FText> Problems;
    Obj->Build(true,&Problems);
    for (const FText& Problem:Problems)
    {
        UE_LOG(LogSCImport,Display,TEXT("SC %s build note: %s"),*Name,*Problem.ToString());
    }
    FStaticMeshCompilingManager::Get().FinishCompilation({Obj});
    if (!SaveAsset(Obj)) return nullptr;
    FFileHelper::SaveStringToFile(Hash,*Stamp);
    return Obj;
}
}

