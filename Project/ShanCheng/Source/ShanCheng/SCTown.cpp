#include "SCRiver.h"
#include "Camera/CameraActor.h"
#include "Components/SpotLightComponent.h"
#include "Components/DecalComponent.h"
#include "Materials/MaterialInterface.h"
#include "Components/BoxComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Algo/BinarySearch.h"
#include "GameFramework/CharacterMovementComponent.h"

using namespace SCX;

void Route::Add(FVector X)
{
    if (!P.IsEmpty())
    {
        float D=FVector::Dist(P.Last(),X);
        if (D<.01f) return;
        Length+=D;
    }
    P.Add(X);Arc.Add(Length);
}
FVector Route::Get(float Along) const
{
    if (P.IsEmpty()) return FVector::ZeroVector;
    if (Along<=0.f) return P[0];
    if (Along>=Length) return P.Last();
    const int32 N=FMath::Clamp(Algo::LowerBound(Arc,Along),1,Arc.Num()-1);
    return FMath::Lerp(P[N-1],P[N],(Along-Arc[N-1])/(Arc[N]-Arc[N-1]));
}
FVector Route::Dir(float Along,float Span) const {return (Get(Along+Span)-Get(Along-Span)).GetSafeNormal();}
float Route::Closest(const FVector& At,float& DistSq) const
{
    float BestDistance=0.f;
    DistSq=MAX_flt;
    for (int32 K=1;K<P.Num();++K)
    {
        const FVector V=P[K]-P[K-1];
        const double A=FMath::Clamp(FVector::DotProduct(At-P[K-1],V)/V.SizeSquared(),0.,1.);
        const float D=FVector::DistSquared(At,P[K-1]+V*A);
        if (D<DistSq)
        {
            DistSq=D;
            BestDistance=FMath::Lerp(Arc[K-1],Arc[K],A);
        }
    }
    return BestDistance;
}


// X, rolling radius, distance to sidewall, transverse correction (cm).
// Fit from paired low tyre arcs on the ten locally stored CC0 vehicles.
namespace SCWheelFit
{
    struct Tire { double X, Radius, Half, Bias; };
    static constexpr Tire Hubs[10][2]={
        {{-146.61,32.74,97.61,-.35},{127.41,34.27,97.65,-.67}},
        {{-132.69,31.92,91.85,-.51},{148.61,31.94,91.90,-.59}},
        {{-128.37,30.66,83.67,-.37},{126.76,32.15,83.58,-.32}},
        {{-130.92,31.02,89.84,-.46},{139.44,32.89,89.68,-.50}},
        {{-133.44,33.22,90.38,.05},{137.77,32.40,90.35,.12}},
        {{-137.46,32.91,93.28,-.22},{148.72,33.43,93.45,-.40}},
        {{-133.75,31.49,93.17,-.55},{144.68,31.72,93.21,-.61}},
        {{-133.58,32.39,96.11,.16},{142.48,33.92,96.06,-.50}},
        {{-136.56,34.27,96.78,.01},{143.37,33.30,97.04,-.50}},
        {{-134.22,30.52,91.53,.38},{150.57,31.14,92.14,.05}}
    };
    static constexpr int32 Style[10]={2,0,1,2,1,0,1,2,0,1};
    static constexpr float Lens[10]={70.2f,69.5f,61.9f,65.5f,72.1f,66.5f,66.2f,73.8f,62.f,62.f};
    static USpotLightComponent* Glow(AActor* Owner,bool Stop)
    {
        USpotLightComponent* Beam=NewObject<USpotLightComponent>(Owner);
        Beam->SetMobility(EComponentMobility::Movable);
        Beam->SetVisibility(false);
        Beam->SetIntensityUnits(ELightUnits::Lumens);
        Beam->SetInnerConeAngle(Stop?21.f:10.4f);
        Beam->SetOuterConeAngle(Stop?51.f:23.1f);
        Beam->SetSourceRadius(Stop?12.f:7.8f);
        Beam->SetSoftSourceRadius(12.f);
        Beam->SetAttenuationRadius(Stop?341.f:1180.f);
        Beam->SetCastShadows(false);
        Beam->SetAffectGlobalIllumination(false);
        Beam->SetAffectReflection(true);
        Beam->SetIntensity(0.f);
        Beam->SetLightColor(Stop?FLinearColor(.998f,.019f,.006f):FLinearColor(.826f,.896f,1.f),false);
        Beam->SetVolumetricScatteringIntensity(Stop?.079f:.251f);
        Beam->RegisterComponent();
        return Beam;
    }
}
void FSCRiver::ProjectContacts()
{
    const FVector Eye=Frame.P;
    int32 MotorIndex=0,FootIndex=0;
    auto CastPatch=[](auto& Pool,int32& Cursor,FVector P,double Yaw,double Width,double Length,double Height)
    {
        if (Cursor>=Pool.Num()) return;
        auto* Patch=Pool[Cursor++];
        Patch->SetWorldTransform(FTransform(FRotator(-90.,Yaw,0.),P,FVector(Height,Width,Length)));
        if (!Patch->IsVisible()) Patch->SetVisibility(true);
    };
    for (auto* V:Cars)
    {
        if (!V || FVector::DistSquared(V->GetActorLocation(),Eye)>4700.*4700.) continue;
        FVector P=V->GetActorLocation();
        P.Z-=V->bUtility?19.:7.;
        CastPatch(GarageContact,MotorIndex,P,V->GetActorRotation().Yaw,146.,V->bUtility?283.:264.,19.);
    }
    for (const auto& V:Traffic)
    {
        if (FVector::DistSquared(V.Last,Eye)>4030.*4030. || FMath::Abs(V.Last.Z-Eye.Z)>1832.) continue;
        CastPatch(GarageContact,MotorIndex,V.Last,V.Xform.Rotator().Yaw,V.Width*.705,V.Length*.586,11.);
    }
    auto Shoes=[&](ASCRider* Actor)
    {
        if (!Actor || FootIndex+1>=ShoeContact.Num() || Actor->bFallingNow || Actor->bSeated ||
            FVector::DistSquared(Actor->GetActorLocation(),Eye)>1810.*1810.) return;
        const auto* Mesh=Actor->GetMesh();
        if (!Mesh || (Actor!=Hero && !Mesh->WasRecentlyRendered(.17f))) return;
        for (int K=0;K<2;++K)
        {
            const FVector Ball=Mesh->GetSocketLocation(K?TEXT("ball_r"):TEXT("ball_l"));
            const FVector Ankle=Mesh->GetSocketLocation(K?TEXT("foot_r"):TEXT("foot_l"));
            FVector P=FMath::Lerp(Ankle,Ball,.414);
            P.Z=FMath::Min(Ball.Z-4.,Ankle.Z-9.);
            CastPatch(ShoeContact,FootIndex,P,(Ball-Ankle).Rotation().Yaw,12.5,21.1,8.6);
        }
    };
    if (!Car && !Crossing) Shoes(Hero);
    for (const auto& N:Folks) if (N.Pawn) Shoes(N.Pawn);
    while (MotorIndex<GarageContact.Num()) GarageContact[MotorIndex++]->SetVisibility(false);
    while (FootIndex<ShoeContact.Num()) ShoeContact[FootIndex++]->SetVisibility(false);
}
void FSCRiver::MotorDetails(float Dt)
{
    using namespace SCWheelFit;
    const FVector Eye=Frame.P, Axis=Frame.R.Vector();
    for (auto& Pool:Rims)
    {
        Pool.Used=0;
        Swap(Pool.Now,Pool.Previous);
    }
    struct Score { int32 Id;double Cost; };
    TArray<Score,TInlineAllocator<64>> Near;
    for (int32 J=0;J<Traffic.Num();++J)
    {
        auto& V=Traffic[J];
        if (V.Style>=10 || V.Style<0) continue;
        const FVector To=V.Last-Eye;
        const double D=To.Size();
        if (D>4550. || FMath::Abs(To.Z)>2060.) continue;
        auto& Pool=Rims[Style[V.Style]];
        if (Pool.Mesh && Pool.Used+1<Pool.Now.Num())
        {
            for (int K=0;K<2;++K)
            {
                const auto& Mount=Hubs[V.Style][K];
                const int Slot=Pool.Used++;
                const FVector Hub(Mount.X,Mount.Bias,Mount.Radius);
                const FQuat SpinRotation(FVector(0,1,0),V.Metres*100./(Mount.Radius*V.Scale));
                const double R=Mount.Radius/33.;
                const double Track=(Mount.Half-.69+1.73*Ease((4350.-D)/882.))/100.;
                const bool bChanged=Pool.Owner[Slot]!=J || FVector::DistSquared(Pool.Previous[Slot].GetLocation(),V.Last)>2400.*2400.;
                Pool.Now[Slot]=FTransform(V.Xform.GetRotation()*SpinRotation,V.Xform.TransformPosition(Hub),FVector(R,Track,R)*V.Scale);
                if (bChanged) Pool.Previous[Slot]=Pool.Now[Slot];
                Pool.Owner[Slot]=J;
            }
        }
        if (D>2820. || Night+.66f*Rain<.05f || FMath::Abs(To.Z)>786.) continue;
        const double Front=FVector::DotProduct(To,Axis);
        if (Front<-1478.) continue;
        const double Cost=D-FMath::Min(490.,Front*.31)-(V.Lit?268.:0.);
        Near.Add({J,Cost});
    }
    for (auto& Pool:Rims) if (Pool.Mesh)
    {
        bool Changed=Pool.Used>0;
        for (int32 K=Pool.Used;K<Pool.Owner.Num();++K) if (Pool.Owner[K]!=INDEX_NONE)
        {
            Changed=true;
            Pool.Now[K]=Pool.Previous[K]=FTransform(FQuat::Identity,FVector(0,0,-9200),FVector(.001));
            Pool.Owner[K]=INDEX_NONE;
        }
        if (Changed)
        {
            Pool.Mesh->BatchUpdateInstancesTransforms(0,Pool.Now,Pool.Previous,true,false,false);
            Pool.Mesh->MarkRenderInstancesDirty();
        }
    }
    Near.Sort([](const Score& A,const Score& B){return A.Cost<B.Cost;});
    const int Count=FMath::Min(5,Near.Num());
    auto Desired=[&](int Id){for (int I=0;I<Count;++I) if (Near[I].Id==Id) return true;return false;};
    for (auto& Pair:PassLamps)
    {
        if (Pair.Source!=INDEX_NONE && (!Desired(Pair.Source) || Frame.bCut))
        {
            Pair.Weight=Frame.bCut?0.f:FMath::Max(0.f,Pair.Weight-6.13f*Dt);
            if (Pair.Weight<=.01f)
            {
                Traffic[Pair.Source].Lit=false;
                Pair.Source=INDEX_NONE;
                for (auto* Light:Pair.Lens) Light->SetVisibility(false);
            }
        }
        if (Pair.Source==INDEX_NONE)
        {
            for (int I=0;I<Count;++I)
            {
                const int Rider=Near[I].Id;
                if (Traffic[Rider].Lit) continue;
                Pair.Source=Rider;Traffic[Rider].Lit=true;
                Pair.Weight=Frame.bCut?.95f:0.f;
                for (auto* Light:Pair.Lens) Light->SetVisibility(true);
                break;
            }
        }
        if (Pair.Source==INDEX_NONE) continue;
        auto& V=Traffic[Pair.Source];
        if (Desired(Pair.Source)) Pair.Weight=FMath::Min(1.f,Pair.Weight+Dt*4.67f);
        const float Falloff=Ease((2840.-FVector::Distance(V.Last,Eye))/873.);
        const float Level=Falloff*Pair.Weight*FMath::Min(1.f,Night+Rain*.66f);
        const FTransform& M=V.Xform;
        for (int K=0;K<3;++K)
        {
            const bool Stop=K==2;
            const double S=K==0?1.:-1.;
            const FVector Posn=(Stop?FVector(-.496*V.Length-9.,0.,63.):FVector(.46*V.Length+6.,S*.298*V.Width,Lens[V.Style]));
            const FQuat Aim=FRotator(Stop?-47.:-9.,Stop?180.:S*3.86,0.).Quaternion();
            auto* Lamp=Pair.Lens[K];
            Lamp->SetWorldLocationAndRotation(M.GetLocation()+M.GetRotation().RotateVector(Posn),M.GetRotation()*Aim);
            Lamp->SetIntensity(Level*(Stop?23.f+V.Brakes*89.f:346.f));
        }
    }
}

void FSCRiver::BuildRoads()
{
    for (const auto& Entry:Items(Data,TEXT("traffic")))
    {
        const auto J=Entry->AsObject();
        const FString Name=Str(J,TEXT("id"));
        Route R; R.Id=Name;R.bFoot=Str(J,TEXT("type"))==TEXT("foot");
        for (const auto& Point:Items(J,TEXT("points"))) R.Add(Triple(Point->AsArray()));
        if (R.P.Num()<2) continue;
        RouteIds.Add(Name,Routes.Add(MoveTemp(R)));
    }
    AActor* TrafficOwner=W->SpawnActor<AActor>();
    if (!TrafficOwner) return;
    auto ContactPool=[&](const TCHAR* Name,int32 Count,TArray<UDecalComponent*>& Pool)
    {
        auto* Material=LoadObject<UMaterialInterface>(nullptr,Name);
        if (!Material) return;
        for (int K=0;K<Count;++K)
        {
            auto* Occluder=NewObject<UDecalComponent>(TrafficOwner);
            Occluder->SetMobility(EComponentMobility::Movable);
            Occluder->SetDecalMaterial(Material);
            Occluder->DecalSize=FVector::OneVector;
            Occluder->SetFadeScreenSize(.0012f);
            Occluder->SetSortOrder(2);
            Occluder->SetVisibility(false);
            Occluder->RegisterComponent();
            Pool.Add(Occluder);
        }
    };
    ContactPool(TEXT("/Game/ShanCheng/Materials/M_ChassisOcclusion.M_ChassisOcclusion"),36,GarageContact);
    ContactPool(TEXT("/Game/ShanCheng/Materials/M_SoleOcclusion.M_SoleOcclusion"),34,ShoeContact);
    UE_LOG(LogTemp,Display,TEXT("SC Contact occlusion chassis=%d feet=%d"),GarageContact.Num(),ShoeContact.Num());

    for (auto& Rig:PassLamps)
        for (int K=0;K<3;++K) Rig.Lens[K]=SCWheelFit::Glow(TrafficOwner,K==2);
    for (int K=0;K<3;++K)
    {
        auto& Pool=Rims[K];
        Pool.Mesh=Sets.FindRef(FName(*FString::Printf(TEXT("Move_Rim%d"),K)));
        if (!Pool.Mesh) continue;
        Pool.Mesh->SetHasPerInstancePrevTransforms(true);
        const int Count=Pool.Mesh->GetInstanceCount();
        Pool.Owner.Init(INDEX_NONE,Count);
        Pool.Now.Init(FTransform(FQuat::Identity,FVector(0,0,-9200),FVector(.001)),Count);
        Pool.Previous=Pool.Now;
    }
    UE_LOG(LogTemp,Display,TEXT("SC Moving traffic: %d wheel pairs in pool and %d lamp sets"),
        Rims[0].Now.Num()+Rims[1].Now.Num()+Rims[2].Now.Num(),int32(UE_ARRAY_COUNT(PassLamps)));
    for (const auto& Entry:Items(Play,TEXT("flow")))
    {
        const auto J=Entry->AsObject();
        const FString Road=Str(J,TEXT("track"));
        const int32 Model=(int32)Number(J,TEXT("car"));
        UInstancedStaticMeshComponent* Set=Sets.FindRef(FName(*FString::Printf(TEXT("Vehicle_%02d"),Model)));
        const int32 Index=(int32)Number(J,TEXT("index"),-1.);
        if (!Set || Set->GetInstanceCount()<=Index || Index<0 || !RouteIds.Contains(Road))
        {
            UE_LOG(LogTemp,Warning,TEXT("SC Missing traffic model %d index %d on %s"),Model,Index,*Road);
            continue;
        }
        StreetCar& V=Traffic.AddDefaulted_GetRef();
        V.Set=Set; V.Style=Model; V.Index=Index; V.Track=RouteIds[Road];
        V.Along=Number(J,TEXT("s"))*100.f;
        V.Cruise=Number(J,TEXT("speed"),9.12)*100.f;
        V.Speed=V.Cruise*.89f;
        V.Length=Number(J,TEXT("length"),4.5)*100.f;
        V.Width=Number(J,TEXT("width"),1.97)*100.f;
        V.Scale=Number(J,TEXT("scale"),1.f);
        V.Offset=Number(J,TEXT("offset"))*100.f;
        Set->GetInstanceTransform(Index,V.Xform,true);
        V.Last=V.Xform.GetLocation();
        auto& History=TrafficPoses.FindOrAdd(Set);
        if (History.Now.Num()==0)
        {
            // The renderer needs previous transforms for moving headlamps,
            // wheels, and their motion vectors. Preserve static parked slots too.
            Set->SetHasPerInstancePrevTransforms(true);
            History.Now.SetNum(Set->GetInstanceCount());
            for (int I=0;I<History.Now.Num();++I) Set->GetInstanceTransform(I,History.Now[I],true);
            History.Previous=History.Now;
        }
        auto* Box=NewObject<UBoxComponent>(TrafficOwner);
        V.Hull=Box;
        Box->SetMobility(EComponentMobility::Movable);
        Box->SetBoxExtent(FVector(V.Length*.469,V.Width*.475,60.));
        Box->SetCollisionProfileName(TEXT("BlockAllDynamic"));
        Box->SetGenerateOverlapEvents(false);
        Box->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);
        Box->SetCollisionResponseToChannel(ECC_Visibility,ECR_Ignore);
        Box->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);
        Box->SetCollisionResponseToChannel(ECC_WorldStatic,ECR_Ignore);
        Box->SetCollisionResponseToChannel(ECC_WorldDynamic,ECR_Ignore);
        Box->SetHiddenInGame(true);
        Box->SetCanEverAffectNavigation(false);
        Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Box->SetWorldLocationAndRotation(V.Last+FVector(0,0,73),V.Xform.GetRotation());
        Box->RegisterComponent();
    }
}
void FSCRiver::Town()
{
    FActorSpawnParameters Spawn;
    Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto AddLocal=[&](const Obj& J,bool Story)
    {
        const int32 Id=Folks.Num();
        auto& N=Folks.AddDefaulted_GetRef();
        N.Info=J; N.bStory=Story; N.Model=(int32)Number(J,TEXT("model"),3);
        N.bWoman=Flag(J,TEXT("woman"),N.Model==14 || N.Model==16 || N.Model==17 || N.Model==6 || N.Model==12 || N.Model==25 || N.Model==29);
        N.P=Pos(J);
        N.Facing=Number(J,TEXT("yaw"));
        N.Pace=Number(J,TEXT("pace"),1.23)*100.f;
        N.Sign=Number(J,TEXT("sign"),1.);
        N.Lane=Number(J,TEXT("lane"))*100.f;
        N.Offset=N.Lane;
        N.Along=Number(J,TEXT("s"))*100.f;
        N.Chat=(int32)Number(J,TEXT("chat"),N.bWoman?0:1);
        N.Prop=(int32)Number(J,TEXT("umbrella"),-1.);
        N.bUmbrella=N.Prop>=0;
        N.Canopy=FMath::Clamp((int32)Number(J,TEXT("canopy")),0,4);
        const FString Track=Str(J,TEXT("track"));
        if (!Story && RouteIds.Contains(Track)) N.Track=RouteIds[Track];
        auto* Body=Bodies.FindRef(N.Model);
        if (!Body) {UE_LOG(LogTemp,Error,TEXT("SC Missing style %d"),N.Model);return;}
        N.Scale=Scales.FindRef(N.Model)*Number(J,TEXT("scale"),1.);
        N.Pawn=W->SpawnActor<ASCRider>(ASCRider::StaticClass(),N.P+FVector(0,0,92.),FRotator(0,N.Facing,0),Spawn);
        if (!N.Pawn) return;
        N.Pawn->Dress(N.Model,Body,N.Scale,true);
        N.Pawn->StreetRole=(int32)Number(J,TEXT("streetRole"));
        if (N.Pawn->StreetRole==8 && N.Chat==16) CookIndex=Id;
        if (!Story && N.Pawn->StreetRole==0)
        {
            // Linear fabric dyes, fed per component. The face, hair, shoes and hands keep their PBR textures.
            static const FVector4 Dyes[]={
                FVector4(1.12,.237,.151,0.),FVector4(.13,.215,.39,0.),FVector4(.287,.52,.45,0.),FVector4(1.314,1.033,.824,0.),
                FVector4(.844,.973,1.31,0.),FVector4(.15,.144,.179,0.),FVector4(.452,.196,.304,0.),FVector4(.76,.568,.365,0.),
                FVector4(.217,.255,.178,0.),FVector4(1.061,.651,.485,0.),FVector4(.334,.419,.574,0.),FVector4(1.34,1.268,1.14,0.),
                FVector4(.332,.157,.117,0.),FVector4(.569,.568,.625,0.),FVector4(.366,.284,.219,0.),FVector4(.103,.228,.291,0.),FVector4(.943,.693,.102,0.)
            };
            const int32 Index=(Id*7+N.Model*13)%UE_ARRAY_COUNT(Dyes);
            N.Pawn->GetMesh()->SetCustomPrimitiveDataVector4(0,Dyes[Index]);
            N.Swatch=FVector3f((float)Dyes[Index].X,(float)Dyes[Index].Y,(float)Dyes[Index].Z);
            N.RangeSlot=(int32)Number(J,TEXT("rangeSlot"),-1.);
            auto* Group=Sets.FindRef(FName(*FString::Printf(TEXT("Move_Distance%02d"),N.Model)));
            if (Group && N.RangeSlot>=0 && N.RangeSlot<Group->GetInstanceCount())
            {
                N.Far=Group;
                if (Group->NumCustomDataFloats!=6) Group->SetNumCustomDataFloats(6);
                N.FarPeriod=FMath::Max(.71f,(float)Number(J,TEXT("rangeHold"),4.8));
                N.FarStride=FMath::Max(58.f,(float)Number(J,TEXT("rangeGait"),142.));
                N.FarCycle=FMath::Frac(Id*.618034f);
            }
        }
        if (N.Pawn->StreetRole==7)
            N.Pawn->GetMesh()->SetCustomPrimitiveDataVector4(0,FVector4(.176,.43,.418,0.));
        N.Pawn->PlaceFeet(N.P,N.Facing);
        N.Pawn->StrideOffset=RNG.FRand();
        N.Pawn->ShoulderLoad=Story && Id==0?1.f:0.f;
        N.Time=RNG.FRandRange(0.f,5.f);N.Idle=RNG.FRandRange(4.6f,22.f);
        if (Story || N.Pawn->StreetRole>0)
        {
            N.Pawn->GetMesh()->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
            // Accessories and grips follow animation, so never skip a held prop's pose.
            N.Pawn->GetMesh()->bEnableUpdateRateOptimizations=false;
        }
    };
    for (const auto& V:Items(Play,TEXT("neighbours"))) AddLocal(V->AsObject(),true);
    for (const auto& V:Items(Play,TEXT("pedestrians"))) AddLocal(V->AsObject(),false);
    int32 MotionLODs=0;
    for (const auto& N:Folks) if (N.Far) ++MotionLODs;
    UE_LOG(LogTemp,Display,TEXT("SC Street cast=%d with far motion=%d"),Folks.Num(),MotionLODs);
    Hero->GetMesh()->RegisterOnBoneTransformsFinalizedDelegate(
        FOnBoneTransformsFinalizedMultiCast::FDelegate::CreateUObject(Hero,&ASCRider::HangParcel));
    for (int32 Id:{0,1,3}) if (Folks.IsValidIndex(Id) && Folks[Id].Pawn)
    {
        auto* Neighbour=Folks[Id].Pawn;
        Neighbour->GetMesh()->RegisterOnBoneTransformsFinalizedDelegate(
            FOnBoneTransformsFinalizedMultiCast::FDelegate::CreateUObject(Neighbour,&ASCRider::HangParcel));
    }
    for (const auto& Pair:Sets)
    {
        if (Pair.Key==TEXT("Move_camCase")) Pair.Value->SetVisibility(Done[7]<1);
        if (Pair.Key==TEXT("Move_recorder")) Pair.Value->SetVisibility(Done[5]<1);
        if (Pair.Key==TEXT("Move_headcam")) Pair.Value->SetVisibility(Done[7]>=4);
        if (Pair.Key==TEXT("Move_robot")) Pair.Value->SetVisibility(!HasRobot());
        if (Pair.Key==TEXT("Move_Iced") || Pair.Key==TEXT("Move_Spice")) Pair.Value->SetVisibility(false);
        if (Pair.Key==TEXT("Move_ticket")) Pair.Value->SetVisibility(!Done.IsValidIndex(3) || Done[3]<2);
        if (Pair.Key==TEXT("Move_pepper")) Pair.Value->SetVisibility(!Done.IsValidIndex(0) || Done[0]<1);
    }
    RefreshExhibit();
}
void FSCRiver::WalkTown(float Dt)
{
    TArray<UInstancedStaticMeshComponent*,TInlineAllocator<10>> DistantChanged;
    const FVector Me=PlayerFeet();
    const FVector Ambulation=Hero && !Car ? Hero->GetVelocity().GetClampedToMaxSize2D(452.) : FVector::ZeroVector;
    const FVector Arrival=Me+Ambulation*.54;
    // Use a broad transition band outside the view, plus a nearby sphere
    // for cutaways, mirrors and fast rotations. On-screen skin quality retains
    // the same pixel threshold as before, including the tighter long lenses.
    const FQuat CameraToWorld=Frame.R.Quaternion();
    const float HalfFieldTangent=FMath::Clamp(FMath::Tan(.5f*FMath::DegreesToRadians(Frame.Fov)),.261f,1.78f);
    const float FullDistance=FMath::Clamp(2310.f/HalfFieldTangent,2260.f,8450.f);
    const float NearbyDistance=Car?1410.f:966.f;
    static const bool ForceAllAround=FParse::Param(FCommandLine::Get(),TEXT("SCAllAround"));
    UInstancedStaticMeshComponent* Brollies[5]={
        Sets.FindRef(TEXT("Move_Umbrella")),Sets.FindRef(TEXT("Move_Umbrella1")),Sets.FindRef(TEXT("Move_Umbrella2")),
        Sets.FindRef(TEXT("Move_Umbrella3")),Sets.FindRef(TEXT("Move_Umbrella4"))};
    auto* Skimmer=Sets.FindRef(TEXT("Move_Skimmer"));
    auto* Bag=Sets.FindRef(TEXT("Move_Packet"));
    auto* Carry=Sets.FindRef(TEXT("Move_Pole"));
    bool Dirty=false;
    for (int32 Id=0;Id<Folks.Num();++Id)
    {
        auto& N=Folks[Id];ASCRider* Body=N.Pawn;if (!Body) continue;
        const bool InTalk=Panel==Screen::Talk && Talker==Id;
        auto* Umbrellas=Brollies[N.Canopy];
        const float Range=FVector::Dist(Me,N.P);
        const float Eye=FVector::Dist(Frame.P,N.P);
        N.Time+=Dt;
        N.Pause-=Dt;N.Greeting-=Dt;N.Idle-=Dt;
        if (!N.bStory && N.Idle<0.f)
        {
            N.Idle=RNG.FRandRange(14.f,42.f);
            if (Range>275.f) N.Pause=RNG.FRandRange(.9f,3.62f);
        }
        const float FacingMe=(Me-N.P).Rotation().Yaw;
        const float Towards=FMath::FindDeltaAngleDegrees(N.Facing,FacingMe);
        const bool Glance=Range<419.f && FMath::Abs(Towards)<96.f && !Car;
        if (N.bStory || !Routes.IsValidIndex(N.Track))
        {
            float Angle=Number(N.Info,TEXT("yaw"));
            if (Body->StreetRole>=6)
            {
                const float Want=(InTalk || Glance) ? FMath::Clamp(FMath::FindDeltaAngleDegrees(Angle,FacingMe),-12.f,12.f):0.f;
                Angle+=Want*.43f;
            }
            else if (InTalk)
            {
                // Step the front basket out of the exchange. The pole follows
                // the body and the eyes still turn toward the visitor.
                Angle=FacingMe;
                if (Id==0 && Receiver==0 && Transfer>=0.f)
                    Angle-=32.f*(1.f-Ease((Transfer-1.93f)/.80f));
            }
            else if (Glance) Angle+=.39f*FMath::FindDeltaAngleDegrees(Angle,FacingMe);
            N.Facing=FMath::FixedTurn(N.Facing,Angle,Dt*(InTalk?180.f:54.f));
            N.Speed=0.f;
            if (N.bStory && !Met.Contains(Id) && Glance && Range<316.f && N.Idle<0.f && !InTalk)
            {N.Greeting=1.16f;N.Idle=RNG.FRandRange(19.f,33.f);}
            N.Idle=N.bStory && N.Idle<-6.f ? 0.f:N.Idle;
        }
        else
        {
            const Route& R=Routes[N.Track];
            float Want=N.Pause<=0.f && !InTalk ? N.Pace:0.f;
            const FVector Dir=R.Dir(N.Along,90.f);
            const FVector Forward=Dir*N.Sign;
            const FVector Right=FVector::CrossProduct(FVector::UpVector,Dir).GetSafeNormal();
            float Swerve=0.f,Brake=1.f;
            auto Yield=[&](const FVector& Other,float Radius)
            {
                const FVector V=Other-N.P;
                if (FMath::Abs(V.Z)>128. || V.SizeSquared()>FMath::Square(330.)) return;
                const float D=FVector::DotProduct(V,Forward);
                const float Lateral=FVector::DotProduct(V,Right);
                if (D<-37.f || FMath::Abs(Lateral)>Radius+30.f) return;
                if (D<225.f)
                {
                    const float SideStep=FMath::Abs(Lateral)<2.8f?N.Sign:(Lateral>0?-1.f:1.f);
                    const float Need=Radius+18.f-FMath::Min(FMath::Abs(Lateral),Radius);
                    const float Goal=N.Offset+SideStep*Need-N.Lane;
                    Swerve+=Goal*Ease((238.f-D)/119.f);
                }
                if (D>=-4.f && FMath::Abs(Lateral)<Radius) Brake=FMath::Min(Brake,Ease((D-Radius)/77.f));
            };
            const bool Shelter=N.bUmbrella && Rain>.4f;
            Yield(Me,Car?146.f:Shelter?104.f:81.f);
            if (Chase.Active()) Yield(Chase.Bot,Shelter?124.f:93.f);
            // Anticipate a crossing pedestrian instead of stopping underneath
            // the player, particularly where the curb cuts meet the shop lane.
            if (Ambulation.SizeSquared2D()>78.*78. && Range<502.f)
            {
                const float Radius=Shelter?126.f:99.f;
                const float CrossingOffset=FVector::DotProduct(Arrival-N.P,Right);
                const float Along=FVector::DotProduct(Arrival-N.P,Forward);
                if (Along>-148.f && Along<291.f && FMath::Abs(CrossingOffset)<Radius)
                {
                    const float Drift=Ease((Radius-FMath::Abs(CrossingOffset))*.017f);
                    if (Along<46.f && CrossingOffset*FVector::DotProduct(Ambulation,Right)<1000.)
                    {
                        const float H=Along>0.f?-1.f:1.f;
                        if (H>0.f) Want=FMath::Max(Want,N.Pace*(1.f+.21f*Drift));
                        Swerve-=FMath::Sign(CrossingOffset)*77.f*Drift;
                    }
                    else if (Along>0.f) Brake=FMath::Min(Brake,1.f-Drift*Ease((294.f-Along)/123.f));
                }
            }
            for (const auto& Other:Folks) if (&Other!=&N) Yield(Other.P,Other.bUmbrella && Rain>.4f?105.f:65.f);
            const float Boundary=R.Id==TEXT("gallery")?86.f:R.Id==TEXT("river")?114.f:134.f;
            float Offset=FMath::Clamp(N.Lane+Swerve,-Boundary,Boundary);
            if (Chase.Active() && Chase.Stage==2 && R.Id==TEXT("street"))
            {
                // Pass the booth on the curb side with normal lateral velocity.
                const float Divert=FMath::Max(Ease(float((N.P.X-16080.)/440.)),
                    Ease((975.f-FMath::Abs(float(N.P.X-11370.)))/474.f));
                Offset=FMath::Lerp(Offset,FMath::Min(Offset,Shelter?-103.f:-44.f),Divert);
            }
            const float Sidestep=FMath::Clamp((Offset-N.Offset)*2.63f,-83.f,83.f);
            if (!InTalk) N.Offset+=Sidestep*Dt;
            Want*=Brake;
            const float AngleShift=FMath::RadiansToDegrees(FMath::Atan2(Sidestep*N.Sign,FMath::Max(64.f,N.Speed)));
            const float Goal=InTalk?FacingMe:Forward.Rotation().Yaw+FMath::Clamp(AngleShift,-33.f,33.f);
            N.Facing=FMath::FixedTurn(N.Facing,Goal,Dt*157.f);
            const float Dot=FVector::DotProduct(Forward,FRotator(0,N.Facing,0).Vector());
            N.Speed=FMath::FInterpTo(N.Speed,Want*Ease(Dot*1.51f),Dt,6.76f);
            if (!InTalk) N.Along+=N.Speed*Dt*N.Sign;
            if (N.Along>R.Length-67.f || N.Along<67.f)
            {
                N.Along=FMath::Clamp(N.Along,70.f,R.Length-70.f);
                N.Sign=N.Along>R.Length*.5f?-1.f:1.f;
                N.Speed=0.f;N.Lane=FMath::Abs(N.Lane)*N.Sign;N.Pause=RNG.FRandRange(1.14f,4.f);
            }
            FVector Next=R.Get(N.Along)+Right*N.Offset;
            if (!InTalk && (Eye<3750.f || !N.bInDistance || (uint32(GFrameCounter)+Id)%11u==0u))
            {
                FCollisionQueryParams Ignored(SCENE_QUERY_STAT(SCCrowd),true,Body);
                FHitResult Hit;
                if (W->LineTraceSingleByChannel(Hit,Next+FVector(0,0,42),Next-FVector(0,0,37),ECC_Visibility,Ignored)
                    && Hit.ImpactNormal.Z>.69 && FMath::Abs(Hit.ImpactPoint.Z-Next.Z)<27.f) N.FloorShift=Hit.ImpactPoint.Z-Next.Z;
                else N.FloorShift=0.f;
            }
            if (!InTalk && !Car && FMath::Abs(Me.Z-Next.Z)<99.)
            {
                // Keep a walking character out of the player's blocking capsule.
                // Project the correction into lane coordinates so no position is
                // ever lost on the next tick. Constrain motion along the track.
                const FVector Away=(Next-Me).GetSafeNormal2D();
                const double Separate=FVector::Dist2D(Next,Me);
                if (Separate<75. && !Away.IsNearlyZero())
                {
                    const FVector Shift=Away*FMath::Min(75.-Separate,Dt*188.);
                    const float WalkBack=FVector::DotProduct(Shift,Dir);
                    const float NewOffset=FMath::Clamp(N.Offset+float(FVector::DotProduct(Shift,Right)),-Boundary,Boundary);
                    const float Advance=WalkBack*N.Sign;
                    N.Along=FMath::Clamp(N.Along+WalkBack,69.f,R.Length-69.f);
                    N.Offset=NewOffset;
                    Next=R.Get(N.Along)+Right*N.Offset;
                    if (Advance<0.f) N.Speed=FMath::Max(0.f,N.Speed+Advance/FMath::Max(.004f,Dt));
                }
            }
            if (!InTalk) {Next.Z+=N.FloorShift;N.P=Next;}
        }
        Body->MovementSpeed=InTalk?0.f:N.Speed;
        if (!N.bInDistance) Body->PlaceFeet(N.P,N.Facing,false);
        Body->LookYaw=FMath::FInterpTo(Body->LookYaw,Glance || InTalk?FMath::Clamp(Towards,-48.f,48.f):9.f*FMath::Sin(N.Time*.57f+Id),Dt,6.1f);
        Body->bAttending=Glance || InTalk;
        Body->FocusYaw=(Glance || InTalk) ? FMath::Clamp(Towards-Body->LookYaw,-12.f,12.f):0.f;
        Body->FocusPitch=(Glance || InTalk) ? FMath::Clamp(float(FMath::RadiansToDegrees(
            FMath::Atan2(Me.Z+164.3-N.P.Z-168.5*Body->StrideScale,FMath::Max(61.,FVector::Dist2D(Me,N.P))))),-10.f,10.f):0.f;
        if (!InTalk && Id!=Shouter) Body->Mouth=0.f;
        const bool WithUmbrella=N.bUmbrella && Rain>.29f && N.P.Z<5400.;
        if (N.Far)
        {
            const FVector Local=CameraToWorld.UnrotateVector(N.P+FVector(0.,0.,90.)-Frame.P);
            const float Slack=N.bInDistance?.169f:.287f;
            const float Ahead=FMath::Max(.0f,(float)Local.X);
            const bool Outside=Local.X<-128. || FMath::Abs(Local.Y)>Ahead*(HalfFieldTangent+Slack)+146. ||
                FMath::Abs(Local.Z)>Ahead*(HalfFieldTangent*.687f+Slack)+203.;
            const float Boundary=(Outside && !ForceAllAround)?NearbyDistance:FullDistance;
            // Distance impostors animate without moving the hidden skeletal pawn.
            // Never leave its old capsule in the street, and keep physical people
            // near the player even when a camera is looking elsewhere.
            const float NearPlayer=Car?950.f:480.f;
            const bool Away=!InTalk && Range>NearPlayer*(N.bInDistance?.94f:1.08f) && Eye>Boundary*(N.bInDistance?.937f:1.061f);
            const bool Change=Away!=N.bInDistance;
            N.FarCycle=FMath::Frac(N.FarCycle+(N.Speed*Dt)/FMath::Max(42.f,N.FarStride*N.Scale));
            N.FarBlend=FMath::FInterpTo(N.FarBlend,Ease((N.Speed-5.f)/79.f),Dt,12.f);
            if (Change)
            {
                N.bInDistance=Away;
                if (!Away) Body->PlaceFeet(N.P,N.Facing,false);
                Body->SetActorEnableCollision(!Away);
                Body->SetActorTickEnabled(!Away);
                Body->GetMesh()->SetVisibility(!Away);
                Body->GetMesh()->SetComponentTickEnabled(!Away);
            }
            if (Away || Change)
            {
                if (Away) Body->WalkDistance+=N.Speed*Dt;
                const FTransform Loc(FRotator(0.,N.Facing,0.),Away?N.P:N.P-FVector(0.,0.,3716.),FVector(Away?N.Scale:.001f));
                N.Far->UpdateInstanceTransform(N.RangeSlot,Loc,true,false,Change);
                const float DyeValues[]={N.FarCycle,FMath::Frac(N.Time/N.FarPeriod),
                    N.FarBlend+(WithUmbrella?2.f:0.f),N.Swatch.X,N.Swatch.Y,N.Swatch.Z};
                N.Far->SetCustomData(N.RangeSlot,MakeArrayView(DyeValues),false);
                DistantChanged.AddUnique(N.Far);
            }
        }
        Body->Wave=FMath::FInterpTo(Body->Wave,N.Greeting>0.f && !WithUmbrella?1.f:0.f,Dt,6.42f);
        Body->Umbrella=FMath::FInterpTo(Body->Umbrella,WithUmbrella?1.f:0.f,Dt,8.f);
        if (N.Prop>=0 && Umbrellas && N.Prop<Umbrellas->GetInstanceCount() && (WithUmbrella || N.bWasSheltered))
        {
            N.bWasSheltered=WithUmbrella;
            N.CanopyRadius=0.f;
            const FVector Hand=Body->GetMesh()->GetSocketLocation(TEXT("hand_l"));
            if (WithUmbrella && Body->Umbrella>.64f)
            {
                const FVector Grip=Hand+Body->GetMesh()->GetComponentTransform().TransformVector(FVector(-4.66,5.63,.57));
                FVector Attach=!N.bInDistance && Eye<3270.f && Body->GetMesh()->WasRecentlyRendered(.17f) ? Grip : N.P+FRotator(0.,N.Facing,0.).RotateVector(FVector(26.,-25.1,132.)*N.Scale);
                Attach.Z=FMath::Clamp(Attach.Z,N.P.Z+115.,N.P.Z+145.);
                const FRotator R(12.6f+FMath::Sin(N.Time*2.1f)*1.77f,N.Facing,9.3f+FMath::Cos(N.Time*1.78f));
                const FTransform Cloth(R,Attach,FVector(.96));
                N.RainCentre=Cloth.TransformPosition(FVector(0.,0.,74.));
                N.RainNormal=Cloth.GetUnitAxis(EAxis::Z);
                constexpr float Sizes[5]={56.93f,60.29f,51.65f,57.03f,59.14f};
                N.CanopyRadius=Sizes[N.Canopy];
                Umbrellas->UpdateInstanceTransform(N.Prop,Cloth,true,false,false);
            }
            else Umbrellas->UpdateInstanceTransform(N.Prop,FTransform(FRotator::ZeroRotator,N.P-FVector(0,0,4631),FVector(.01f)),true,false,false);
            Dirty=true;
        }
        if (Body->StreetRole>=6 && Body->StreetRole<=8)
        {
            // Shop fixture positions and the hand targets share the measured
            // store frame. Set them before this actor's animation update.
            const FVector Origin=Pos(N.Info,TEXT("workbench"));
            Body->CounterAge=N.Time;
            const float t=N.Time;
            FVector RightT=Origin,LeftT=Origin;
            if (Body->StreetRole==8)
            {
                if (Id==CookIndex && Done[7]>=4 && (Eye<4290.f || Range<3590.f))
                {
                    if (auto* CameraCase=Sets.FindRef(TEXT("Move_headcam")))
                    {
                        const FTransform Head=Body->GetMesh()->GetSocketTransform(TEXT("head"));
                        const FQuat Axes=FRotationMatrix::MakeFromXZ(Head.GetUnitAxis(EAxis::Y),Head.GetUnitAxis(EAxis::X)).ToQuat();
                        CameraCase->SetVisibility(true);
                        CameraCase->UpdateInstanceTransform(0,FTransform(Axes,Head.GetLocation(),FVector(N.Scale)),true,true,false);
                    }
                }
                // Boil, circle, scoop, lift, drain, settle. The screen and
                // the handle have one transform, including while talking.
                const float Beat=FMath::Fmod(t,6.87f);
                const float H=Ease((Beat-2.81f)*1.18f)*(1.f-Ease((Beat-5.55f)*1.04f));
                const float Drain=H*FMath::Sin(Beat*21.5f);
                const float C=FMath::Cos(t*2.367f),S=FMath::Sin(t*2.367f);
                const FTransform Utensil(FRotator(0,7.55f*C+5.3f*H,3.25f+.77f*C+7.06f*H+Drain*2.f),
                    Origin+FVector(97.5f+6.45f*C-5.72f*H,4.2f+4.11f*S,119.f+1.12f*S+13.7f*H+1.14f*Drain));
                if (Skimmer && Skimmer->GetInstanceCount())
                    Skimmer->UpdateInstanceTransform(0,Utensil,true,false,false);
                // Grip centre at 71.1% along the tapered handle between the brass bands.
                // The animation node solves the wrist from this point, not the other way around.
                RightT=Utensil.TransformPosition(FVector(0.,8.7+34.5*.711,-.8+21.1*.711));
                Body->WorkTool=Utensil.GetRotation();
                LeftT=Origin+FVector(134.8f+1.7f*S,42.7f+4.86f*H,104.1f+2.68f*C+9.7f*H);
            }
            else if (Body->StreetRole==7)
            {
                const float Tap=FMath::Pow(FMath::Max(0.f,FMath::Sin(t*10.07f)),2.f);
                const float Lift=Ease((FMath::Cos(t*1.58f)-.17f)*1.46f);
                RightT=Origin+FVector(75.f+7.1f*FMath::Sin(3.3f*t),32.7f+4.6f*Lift,98.1f+1.1f*Tap+14.f*Lift);
                LeftT=Origin+FVector(111.2f-4.f*FMath::Cos(2.21f*t),30.6f+9.f*Lift,102.2f+13.4f*Lift);
            }
            else
            {
                const float H=Ease(.312f+.775f*FMath::Cos(1.482f*t+.044f*FMath::Sin(t)));
                const float S=FMath::Sin(3.93f*t);
                const FTransform Packet(FRotator(7.f*H,9.f*S,-4.f-5.3f*H),
                    Origin+FVector(93.6f+1.8f*S,56.5f+2.2f*H,106.f+12.66f*H));
                if (Bag && Bag->GetInstanceCount()) Bag->UpdateInstanceTransform(0,Packet,true,false,false);
                RightT=Packet.TransformPosition(FVector(-14.,5.6,4.21));
                const float Fold=Ease(.66f+FMath::Sin(3.452f*t));
                LeftT=Packet.TransformPosition(FVector(15.-6.7*Fold,5.4,3.72+10.*Fold));
            }
            // The cook faces out towards -Y, so a screen-left fixture
            // is reached with the vendor's anatomical left hand.
            Body->RightTarget=LeftT;
            Body->LeftTarget=RightT;
        }
        if (Id==0 && Carry)
        {
            FVector Shoulder=N.P+FVector(0,0,149.6*N.Scale)+Body->GetActorRightVector()*(-15.72*N.Scale);
            if (Body->GetMesh()->WasRecentlyRendered(.34f) && Eye<5320.f)
            {
                const FVector Bone=Body->GetMesh()->GetSocketLocation(TEXT("upperarm_l"));
                if (Bone.Z>N.P.Z+100.)
                    Shoulder=Bone+Body->GetMesh()->GetComponentTransform().TransformVector(FVector(-3.35,1.64,7.18));
            }
            const float Rock=FMath::Sin(N.Time*1.63f)*.49f;
            Carry->UpdateInstanceTransform(0,FTransform(FRotator(1.17f+Rock,N.Facing,0.f),Shoulder,FVector(N.Scale)),true,false,false);
        }
    }
    for (auto* Mesh:DistantChanged) Mesh->MarkRenderInstancesDirty();
    if (Dirty) for (auto* Part:Brollies) if (Part) Part->MarkRenderInstancesDirty();
}

void FSCRiver::StreetFlow(float Dt)
{
    if (Traffic.IsEmpty()) return;
    for (auto& Batch:TrafficPoses) Swap(Batch.Value.Now,Batch.Value.Previous);
    for (auto& V:Traffic)
    {
        const Route& R=Routes[V.Track];
        const FVector Front=R.Dir(V.Along,173.f);
        const FVector Right=FVector::CrossProduct(FVector::UpVector,Front).GetSafeNormal();
        const FVector Ahead=R.Dir(FMath::Min(R.Length,V.Along+1170.f),215.f);
        const float Curvature=1.f-(float)FVector::DotProduct(Front,Ahead);
        const FVector Centre=R.Get(V.Along);
        float Pace=FMath::Lerp(V.Cruise,FMath::Min(V.Cruise,371.f),Ease(Curvature*3.45f));
        float Desired=0.f;
        const float Room=FMath::Clamp(V.Speed*.73f+775.f,790.f,2610.f);
        auto Slow=[&](float D,float OtherSpeed)
        {
            if (D>Room) return;
            float Stop=FMath::Clamp((D-92.f)/(Room-92.f),0.f,1.f);
            float Safe=OtherSpeed*FMath::Clamp(D/327.f,0.f,1.f)+FMath::Sqrt(Stop)*V.Cruise;
            Pace=FMath::Min(Pace,Safe);
        };
        for (const auto& Other:Traffic)
        {
            if (&V==&Other || V.Track!=Other.Track) continue;
            float Gap=Other.Along-V.Along;
            if (Gap<0.f) Gap+=R.Length;
            Slow(Gap-(Other.Length+V.Length)*.50f,Other.Speed);
        }
        const float Remaining=R.Length-V.Along;
        for (auto* Parked:Cars)
        {
            const FVector To=Parked->GetActorLocation()-Centre;
            if (FMath::Abs(To.Z)>228.f || To.SizeSquared2D()>FMath::Square(3450.f)) continue;
            const float D=FVector::DotProduct(To,Front);
            const float LaneCross=FVector::DotProduct(To,Right);
            const float Cross=LaneCross-V.Offset;
            // Give the driver's door and the person beside it a clear lane.
            if (D>0.f && FMath::Abs(Cross)<478.f)
            {
                const FVector Passenger=Hero->Feet()-Parked->GetActorLocation();
                const float RangeSq=Passenger.SizeSquared();
                const bool Approaching=!Car && Parked->bParked && RangeSq<FMath::Square(617.) &&
                    (RangeSq<FMath::Square(338.) || FVector::DotProduct(Hero->GetVelocity(),Passenger.GetSafeNormal2D())<-56.);
                // Anticipate the curb crossing while the driver approaches the car.
                // Leave visibility through to the open door, then accelerate gently.
                if (Crossing==Parked || Approaching)
                {
                    const float Gap=D-569.f-V.Length*.5f;
                    if (D>V.Length*.5f+221.f || V.Speed<156.f)
                    {
                        Slow(Gap,0.f);
                        const float Distance=FMath::Max(0.f,Gap-91.f);
                        Pace=FMath::Min(Pace,FMath::Sqrt(2.f*408.f*Distance));
                    }
                }
            }
            // Leave space ahead of an approaching driver at an oblique merge.
            // Project the player's true sideways speed and slow before we
            // physically occupy the taper. Continue at the driver's speed
            // once a safe bumper gap is available.
            if (Car==Parked && D>0.f && D<2920.f && FMath::Abs(Cross)<785.f &&
                (R.Id.StartsWith(TEXT("r")) || R.Id.StartsWith(TEXT("u"))))
            {
                const FVector Velocity=Parked->GetVelocity();
                const float InLine=FVector::DotProduct(Velocity,Front);
                const float LateralSpeed=FVector::DotProduct(Velocity,Right);
                const float Future=Cross+LateralSpeed*1.83f;
                const bool Taper=R.Id==TEXT("r10") && Centre.X>20200. && Centre.X<26800. &&
                    Cross>0.f && InLine>57.f && LateralSpeed<-13.f;
                const bool Incoming=FMath::Abs(Cross)<219.f ||
                    (Cross*LateralSpeed<0.f && (FMath::Abs(Future)<222.f || Future*Cross<0.f));
                if (Incoming || Taper)
                {
                    const float Gap=D-264.f-V.Length*.50f;
                    const float Target=FMath::Max(0.f,InLine);
                    if (Gap>0.f || D>110.f || FMath::Abs(Cross)<200.f)
                    {
                        const float Trailing=Target*FMath::Clamp((Gap-76.f)/300.f,0.f,1.f);
                        const float Cushion=FMath::Max(0.f,Gap-335.f);
                        const float Safe=FMath::Sqrt(Trailing*Trailing+2.f*315.f*Cushion);
                        Pace=FMath::Min(Pace,Safe);
                    }
                }
            }
            // The river lay-by occupies the outer portion of the 7.08 m
            // carriageway. Taper both streams past it instead of sending
            // an overtaking car through traffic in the neighbouring lane.
            if (Parked->bParked && D>-2730.f && D<3290.f &&
                (R.Id==TEXT("r10") || R.Id==TEXT("r12")))
            {
                const bool Outside=R.Id==TEXT("r10");
                const float Edge=LaneCross+(Outside?168.7f:-168.7f);
                if (Edge>176.f && Edge<301.f)
                {
                    const float Taper=Ease((3290.f-D)/2290.f)*Ease((D+2730.f)/2010.f);
                    Desired=FMath::Min(Desired,-(Outside?173.1f:68.5f)*Taper);
                    continue;
                }
            }
            if (D<-1410.f || FMath::Abs(Cross)>236.f) continue;
            if (Parked->bParked && R.Id==TEXT("r02"))
            {
                const float Sign=-1.f;
                Desired=Sign*284.f*Ease((2830.f-D)/1870.f)*Ease((D+1470.f)/823.f);
            }
            else if (D>0.f && FMath::Abs(Cross)<205.f)
                Slow(D-254.f-V.Length*.5f,FMath::Max(0.f,(float)FVector::DotProduct(Parked->GetVelocity(),Front)));
        }
        if (!Car)
        {
            const FVector To=Hero->Feet()-V.Last;
            const float D=FVector::DotProduct(To,Front);
            float Lateral=FVector::DotProduct(To,Right);
            const float Shift=FVector::DotProduct(Hero->GetVelocity(),Right);
            if (D>0.f && D<2500.f && FMath::Abs(To.Z)<193.f)
            {
                float PredictedLane=Lateral+FMath::Clamp(D/FMath::Max(375.f,V.Speed),0.f,1.43f)*Shift;
                if (FMath::Abs(Lateral)<164.f || FMath::Abs(PredictedLane)<183.f || PredictedLane*Lateral<0.)
                    Slow(D-V.Length*.5f-89.f,0.f);
            }
        }
        if (Remaining<468.f)
        {
            // The end of each surveyed road is outside the playable loop. Do not introduce a car over the player.
            const FVector Exit=R.Get(0.);
            if (FVector::Dist2D(PlayerFeet(),Exit)<1210.f) Pace=0.f;
        }
        V.Brakes=FMath::FInterpTo(V.Brakes,(Pace<V.Speed-51.f || Pace<26.f)?1.f:0.f,Dt,12.f);
        V.Speed=FMath::FInterpConstantTo(V.Speed,Pace,Dt,Pace>V.Speed?201.f:Pace<50.f?996.f:437.f);
        V.Metres+=V.Speed*Dt*.01;
        V.Offset=FMath::FInterpTo(V.Offset,Desired,Dt,3.48f);
        V.Along+=V.Speed*Dt;
        const bool Wrapped=V.Along>=R.Length;
        if (Wrapped) V.Along=FMath::Fmod(V.Along,R.Length);
        const FVector Tangent=R.Dir(V.Along,176.f);
        const FVector Lateral=FVector::CrossProduct(FVector::UpVector,Tangent).GetSafeNormal();
        FVector P=R.Get(V.Along)+Lateral*V.Offset;
        // The route spline marks the reflector at the centre of a lane.
        // Put the scanned bottom of the tyre on the asphalt beneath it.
        if (R.Id.StartsWith(TEXT("r"))) P.Z-=2.99;
        else if (R.Id.StartsWith(TEXT("u"))) P.Z-=3.33;
        else if (R.Id.StartsWith(TEXT("span"))) P.Z-=1.97;
        FRotator Heading=Tangent.Rotation();
        Heading.Yaw+=FMath::Clamp((Desired-V.Offset)*.174f,-11.f,11.f);
        V.Xform=FTransform(Heading,P,FVector(V.Scale));
        auto& Pose=TrafficPoses.FindChecked(V.Set);
        Pose.Now[V.Index]=V.Xform;
        if (Wrapped) Pose.Previous[V.Index]=V.Xform;
        const bool AtRisk=Car && FVector::DistSquared(Car->GetActorLocation(),P)<FMath::Square(3650.);
        if (AtRisk || V.bHeld)
        {
            V.Hull->SetWorldLocationAndRotation(P+FVector(0,0,72.),Heading,false,nullptr,
                (!V.bHeld || Wrapped)?ETeleportType::TeleportPhysics:ETeleportType::None);
            if (AtRisk!=V.bHeld) V.Hull->SetCollisionEnabled(AtRisk?ECollisionEnabled::QueryAndPhysics:ECollisionEnabled::NoCollision);
        }
        V.bHeld=AtRisk;V.Last=P;
    }
    for (auto& Batch:TrafficPoses)
    {
        // Update only the scene's instance data; there is no mesh, material
        // or relevance change requiring a new scene proxy for every frame.
        Batch.Key->BatchUpdateInstancesTransforms(0,Batch.Value.Now,Batch.Value.Previous,true,false,false);
        Batch.Key->MarkRenderInstancesDirty();
    }
    MotorDetails(Dt);
    ProjectContacts();
}

void ASCRider::HangParcel()
{
    if (!ParcelMesh.IsValid() && !OtherParcel.IsValid()) return;
    auto* M=GetMesh();
    auto Place=[&](UInstancedStaticMeshComponent* Item,bool Left)
    {
        if (!Item || !Item->IsRegistered() || !Item->GetInstanceCount()) return;
        const FVector Near=M->GetSocketLocation(Left?TEXT("middle_01_l"):TEXT("middle_01_r"));
        const FVector Out=M->GetSocketLocation(Left?TEXT("middle_02_l"):TEXT("middle_02_r"));
        const FVector Handle=FMath::Lerp(Near,Out,.547)+FVector(0,0,2.171);
        const float Phase=WalkDistance*.0467f;
        const float Motion=FMath::Clamp(MovementSpeed/313.f,0.f,1.f);
        const float Swing=Motion*5.84f*FMath::Sin(Phase-.453f);
        const float Twist=FMath::Sin(Phase*.47f)*Motion*2.69f;
        FRotator Rotation(Swing,ParcelYaw+180.f+Twist,2.12*FMath::Sin(Phase)*Motion);
        // Both actors pinch a different half of the same horizontal handle.
        const FVector Grip=Handle-Rotation.RotateVector(FVector(bCivilian?-2.97:2.97,0.,37.1));
        Item->UpdateInstanceTransform(0,FTransform(Rotation,Grip),true,true,false);
    };
    Place(ParcelMesh.Get(),false);
    Place(OtherParcel.Get(),true);
}
void FSCRiver::HandProp(float Dt)
{
    if (!Hero || Done.Num()<2) return;
    if (LeanIn>=0.f) {LeanIn+=Dt;if (LeanIn>1.147f) LeanIn=-1.f;}
    auto Damp=[&](float& V,float Aim){V=FMath::FInterpConstantTo(V,Aim,Dt,3.28f);};
    auto* Other=Folks.IsValidIndex(Receiver)?Folks[Receiver].Pawn:nullptr;
    const bool Starting=LeanIn>=0.f;
    const bool Free=!Car && !Crossing && PhotoTime<0.f && LiftTime<0.f && !Hero->bSeated;
    const bool Exchanging=Free && Other && Talker==Receiver && Transfer>=0.f && Panel==Screen::Talk;
    if (Exchanging && ApproachTimeLeft<=0.f) Transfer+=Dt;
    const bool WantReturn=FirstItem==1;
    const float T=Transfer;
    const bool Before=Exchanging && T<1.051f;
    const bool Second=Exchanging && WantReturn && T<4.248f;
    const bool UseLeft=Receiver!=0;
    // Both errands may be open. Carry the active parcel. Stow the other when under way.
    int32 Wanted=(Current()==1 && Done[1]==0)?3:Done[0]==1?1:Done[0]==2?2:Done[1]==0?3:0;
    if (Done[7]>=1 && Done[7]<4 && (Current()==7 || Wanted==0) && !Starting) Wanted=4;
    if (Exchanging)
    {
        if (Before) Wanted=FirstItem;
        else if (T<(WantReturn?4.248f:1.93f)) Wanted=0;
    }
    if (!Free || (Starting && LeanIn<.512f)) Wanted=0;
    const float Fetch=Starting?Ease((LeanIn-.073f)/.42f)*(1.f-Ease((LeanIn-.556f)/.551f)):0.f;
    const float A=Exchanging?Ease((T-.23f)/.622f)*(1.f-Ease((T-1.109f)/.59f)):0.f;
    const float B=Exchanging && WantReturn?Ease((T-3.261f)/.75f)*(1.f-Ease((T-4.31f)/.75f)):0.f;
    Hero->ParcelReach=Free?Fetch:0.f;
    Hero->ParcelGrip=ParcelHome;
    Hero->ParcelGive=FMath::Max(A,B);
    float Wrap=Free && (Wanted>0 || Starting || A>.017f || B>.017f)?1.f:0.f;
    if (Starting) Hero->ParcelBlend=Free?Ease(LeanIn/.426f):0.f;
    else Damp(Hero->ParcelBlend,Wrap);
    Hero->ParcelYaw=FMath::FixedTurn(Hero->ParcelYaw,(float)Hero->GetActorRotation().Yaw,Dt*294.f);
    const auto Accessory=[&](int32 I)->UInstancedStaticMeshComponent*
    {
        if (I==1) return Sets.FindRef(TEXT("Move_pepper"));
        if (I==2) return Sets.FindRef(TEXT("Move_Iced"));
        if (I==3) return Sets.FindRef(TEXT("Move_Spice"));
        if (I==4) return Sets.FindRef(TEXT("Move_camCase"));
        return nullptr;
    };
    const int32 Taking=Exchanging && !Before?FirstItem:0;
    const int32 Returning=Second?2:0;
    for (int32 Slot:{0,1,3})
    {
        if (!Folks.IsValidIndex(Slot) || !Folks[Slot].Pawn) continue;
        auto* Body=Folks[Slot].Pawn;
        if (!Exchanging || Slot!=Receiver)
        {
            Body->ParcelMesh.Reset();Body->OtherParcel.Reset();
            Body->ParcelGive=Body->LeftMeet=0.f;
            Damp(Body->ParcelBlend,0.f);Damp(Body->LeftCarry,0.f);
        }
    }
    if (Exchanging)
    {
        const FVector Origin=Hero->Feet();
        const FVector Line=Folks[Receiver].P-Origin;
        const FVector D=Line.GetSafeNormal2D();
        const FVector Right=FVector::CrossProduct(FVector::UpVector,D);
        const FVector Centre=Origin+Line*.5+FVector(0.,0.,114.4);
        const FVector First=Centre+Right*(UseLeft?19.6:1.7);
        const FVector Last=Centre-Right*3.41+FVector(0.,0.,1.31);
        Hero->ParcelGrip=(B>A?Last:First)-D*2.97;
        Other->ParcelYaw=Hero->ParcelYaw;
        Other->ParcelGrip=(UseLeft?Last:First)+D*2.97;
        Other->LeftGrip=First+D*2.97;
        Other->LeftMeet=UseLeft?A:0.f;
        Other->ParcelGive=UseLeft?B:A;
        Damp(Other->LeftCarry,UseLeft?1.f:0.f);
        Damp(Other->ParcelBlend,UseLeft?(WantReturn && T<5.09f?1.f:0.f):1.f);
        Other->ParcelMesh=Accessory(UseLeft?Returning:Taking);
        Other->OtherParcel=Accessory(UseLeft?Taking:0);
        if (bAuto && (FMath::Abs(T-1.036f)<.064f || (WantReturn && FMath::Abs(T-4.221f)<.068f)))
        {
            const bool Left=T<2.f && UseLeft;
            auto Read=[](ASCRider* Body,bool Side)
            {
                return FMath::Lerp(Body->GetMesh()->GetSocketLocation(Side?TEXT("middle_01_l"):TEXT("middle_01_r")),
                    Body->GetMesh()->GetSocketLocation(Side?TEXT("middle_02_l"):TEXT("middle_02_r")),.547)+FVector(0.,0.,2.171);
            };
            const FVector Me=Read(Hero,false),Them=Read(Other,Left);
            const FVector Want=Left?Other->LeftGrip:Other->ParcelGrip;
            UE_LOG(LogTemp,Display,TEXT("SC Grip Meet receiver=%d t=%.3f gap=%.2f wrist1=%.2f wrist2=%.2f dx=%.2f"),
                Receiver,T,Line.Size2D(),FVector::Dist(Me,Hero->ParcelGrip),FVector::Dist(Them,Want),FVector::Dist(Me,Them));
        }
    }
    else {Receiver=INDEX_NONE;Transfer=-1.f;}
    if (Wanted!=OutfitItem)
    {
        Hero->ParcelMesh=Accessory(Wanted);
        if (Wanted>0 && OutfitItem<=0) Hero->ParcelYaw=Hero->GetActorRotation().Yaw;
        OutfitItem=Wanted;
        if (Wanted>0) UE_LOG(LogTemp,Display,TEXT("SC Held food=%d mesh=%d"),Wanted,Hero->ParcelMesh.IsValid());
    }
    const int32 Mask=(1<<Wanted)|(1<<Taking)|(1<<Returning)|((Done[0]<1 || (Starting && LeanIn<.512f))?2:0)|(Done[7]<1?16:0);
    if (Mask!=PropMask)
    {
        for (int32 I=1;I<=4;++I) if (auto* Set=Accessory(I)) Set->SetVisibility((Mask&(1<<I))!=0);
        PropMask=Mask;
    }
}
