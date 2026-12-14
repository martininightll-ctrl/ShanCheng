#include "SCRiver.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "NiagaraEmitterInstance.h"
#include "NiagaraSystemInstanceController.h"
#include "NiagaraSystemInstance.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Engine/World.h"
#include "Components/SkeletalMeshComponent.h"
#include "Camera/CameraActor.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"

using namespace SCX;
class FSCVFX
{
public:
    struct FFeature
    {
        UNiagaraComponent* Niagara=nullptr;
        FVector At=FVector::ZeroVector;
        float Radius=3800.f;
        bool Active=false;
        void Present(bool Show)
        {
            if (!Niagara || Show==Active) return;
            Active=Show;
            if (Show)
            {
                Niagara->SetVisibility(true);
                Niagara->Activate(true);
            }
            else
            {
                Niagara->DeactivateImmediate();
                Niagara->SetVisibility(false);
            }
        }
        void Place(const FVector& P,FRotator R=FRotator::ZeroRotator)
        {
            if (Niagara) Niagara->SetWorldLocationAndRotation(P,R);
        }
    };
    TArray<FFeature> Static;
    FFeature Trail[2],Dust,Splash;
    UInstancedStaticMeshComponent* Flow=nullptr;
    UInstancedStaticMeshComponent* Hub=nullptr;
    UPointLightComponent* BootLight[2]={nullptr,nullptr};
    bool Powered=false;
    FFeature Rain,Exhaust,Tires[2],Drops,Vapour[2],Wake[2],Prow[2];
    UNiagaraSystem* Spark=nullptr;
    UNiagaraSystem* Step=nullptr;
    UNiagaraSystem* Grit=nullptr;
    float LastHit=-1.f;
    float Check=-1.f;
    float LastWet=-1.f;
    bool Sheltered=false;
    bool Inspect=FParse::Param(FCommandLine::Get(),TEXT("SCFXStats"));
    float NextAudit=.82f;
    void Stats(const FFeature& F,AActor* Owner)
    {
        auto* N=F.Niagara;
        if(!IsValid(N))return;
        int32 Count=0;float Time=-1.f;int32 EmitterState=-1;
        auto Controller=N->GetSystemInstanceController();
        if (Controller && Controller->IsValid())
        {
            Controller->WaitForConcurrentTickAndFinalize();
            if (Controller->IsValid())
            {
                Time=Controller->GetAge();
                for (const auto& E:Controller->GetSystemInstance_Unsafe()->GetEmitters())
                {
                    Count+=E->GetNumParticles();
                    EmitterState=(int32)E->GetExecutionState();
                }
            }
        }
        UE_LOG(LogTemp,Display,TEXT("SC Particle %s requested=%d active=%d enabled=%d visible=%d ownerhidden=%d drawn=%d state=%d age=%.2fs n=%d pos=%s"),
            *GetNameSafe(N->GetAsset()),F.Active,N->IsActive(),N->IsRegistered(),N->IsVisible(),Owner->IsHidden(),N->WasRecentlyRendered(.45f),EmitterState,Time,Count,*N->GetComponentLocation().ToString());
    }
};
void FSCRiver::StartEffects()
{
    FX=MakeShared<FSCVFX>();
    TMap<FString,UNiagaraSystem*> Systems;
    for (const TCHAR* Type:{TEXT("Rain"),TEXT("Steam"),TEXT("Cascade"),TEXT("Whitewater"),TEXT("Exhaust"),
            TEXT("Wheels"),TEXT("Bow"),TEXT("Spindrift"),TEXT("Tire"),TEXT("Puddle"),TEXT("Asphalt"),TEXT("Contact"),TEXT("Grit"),TEXT("Fall"),TEXT("IonTrail"),TEXT("Downwash"),TEXT("WashWet")})
    {
        const FString Path=FString::Printf(TEXT("/Game/ShanCheng/FX/NS_%s.NS_%s"),Type,Type);
        auto* System=LoadObject<UNiagaraSystem>(nullptr,*Path);
        if (System) {Systems.Add(Type,System);Keep.Add(System);}
    }
    FX->Step=Systems.FindRef(TEXT("Puddle"));
    FX->Spark=Systems.FindRef(TEXT("Contact"));FX->Grit=Systems.FindRef(TEXT("Grit"));
    auto Add=[&](const FString& Type,const FVector& P,float Scale)
    {
        FSCVFX::FFeature F;
        F.At=P;
        auto* System=Systems.FindRef(Type);
        if (!System) return F;
        auto* Effect=NewObject<UNiagaraComponent>(Camera);
        Effect->bAutoActivate=false;
        Effect->SetMobility(EComponentMobility::Movable);
        Effect->SetAutoDestroy(false);
        Effect->SetAsset(System);
        Effect->SetWorldLocation(P);
        Effect->SetWorldScale3D(FVector(Scale));
        Effect->SetVisibility(false);
        Effect->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Effect->SetCanEverAffectNavigation(false);
        Effect->RegisterComponent();
        F.Niagara=Effect;Keep.Add(Effect);
        F.Radius=Type==TEXT("Steam")?3430.f:15450.f;
        return F;
    };
    FX->Flow=Sets.FindRef(TEXT("Move_V01Flow"));
    FX->Hub=Sets.FindRef(TEXT("Move_V01Hub"));
    if (FX->Flow) FX->Flow->SetVisibility(false);
    if (FX->Hub) FX->Hub->SetVisibility(false);
    FX->Dust=Add(TEXT("Downwash"),Start,1.f);
    FX->Splash=Add(TEXT("WashWet"),Start,1.f);
    for (int K=0;K<2;++K)
    {
        FX->Trail[K]=Add(TEXT("IonTrail"),Start,1.f);
        auto* Source=NewObject<UPointLightComponent>(Camera);
        Source->SetMobility(EComponentMobility::Movable);
        Source->SetCastShadows(false);
        Source->SetIntensityUnits(ELightUnits::Lumens);
        Source->SetIntensity(1.f);Source->SetAttenuationRadius(163.f);Source->SetSourceRadius(6.6f);
        Source->SetLightColor(FLinearColor(.075f,.842f,1.f));
        Source->SetVisibility(false);Source->RegisterComponent();Keep.Add(Source);
        FX->BootLight[K]=Source;
    }
    UE_LOG(LogTemp,Display,TEXT("SC Nozzles flow=%d hub=%d particles=%d"),FX->Flow?FX->Flow->GetInstanceCount():0,
        FX->Hub?FX->Hub->GetInstanceCount():0,int(FX->Trail[0].Niagara && FX->Dust.Niagara && FX->Splash.Niagara));
    FX->Rain=Add(TEXT("Rain"),Start,1.f);
    FX->Drops=Add(TEXT("Asphalt"),Start,1.f);
    FX->Exhaust=Add(TEXT("Exhaust"),Start,1.f);
    FX->Tires[0]=Add(TEXT("Tire"),Start,1.f);
    FX->Tires[1]=Add(TEXT("Tire"),Start,1.f);
    for (int32 i=0;i<2;++i)
    {
        FX->Vapour[i]=Add(TEXT("Wheels"),Start,1.f);
        FX->Prow[i]=Add(TEXT("Bow"),Start,1.f);
        FX->Wake[i]=Add(TEXT("Spindrift"),Start,1.f);
    }
    for (const auto& V:Items(Data,TEXT("effects")))
    {
        const Obj Spec=V->AsObject();
        FString Type=Str(Spec,TEXT("type"));
        if (Type.IsEmpty()) continue;
        Type[0]=FChar::ToUpper(Type[0]);
        FX->Static.Add(Add(Type,Pos(Spec),Number(Spec,TEXT("scale"),1.)));
    }
    UE_LOG(LogTemp,Display,TEXT("SC Niagara systems=%d local effects=%d"),Systems.Num(),FX->Static.Num());
}
void FSCRiver::JetsAfterPose()
{
    if (!FX || !Relay || !W || !IsInGameThread() || (!FX->Powered && Relay->Jets<=.001f)) return;
    // The plume is driven by both boot sockets, not a camera sprite.
    if (FX->Flow && FX->Hub)
    {
        const bool On=Relay && Hero==Relay && bRobot && Relay->Jets>.002f && !Car && !Crossing;
        if (On!=FX->Powered)
        {
            FX->Powered=On;
            FX->Flow->SetVisibility(On); FX->Hub->SetVisibility(On);
            for (int K=0;K<2;++K)
            {
                FX->Trail[K].Present(On);
                if (FX->BootLight[K]) FX->BootLight[K]->SetVisibility(On);
            }
        }
        bool Spray=false;
        if (On)
        {
            const auto Direction=Relay->GetActorForwardVector();
            const auto Lateral=Relay->GetActorRightVector();
            const auto Speed=Relay->GetVelocity();
            FCollisionQueryParams Filter(SCENE_QUERY_STAT(SCRotorClearance),false,Relay);
            auto* Body=Relay->GetMesh();
            for (int K=0;K<2;++K)
            {
                const float FootSide=K?1.f:-1.f;
                const auto Heel=Body->GetSocketLocation(K?TEXT("foot_r"):TEXT("foot_l"));
                const auto Toe=Body->GetSocketLocation(K?TEXT("ball_r"):TEXT("ball_l"));
                const FVector P=FMath::Lerp(Heel,Toe,.169)-FVector(0,0,7.62*Relay->StrideScale);
                const FVector Down=(FVector(0,0,-1.)-FVector(Speed.X,Speed.Y,0)*.000393+Lateral*FootSide*.048).GetSafeNormal();
                const FQuat Axis=FQuat::FindBetweenNormals(FVector(0,0,-1),Down);
                const double Pulse=.98+.068*sin(Age*35.31+FootSide)+.048*sin(Age*17.+FootSide*2.714);
                double L=(.195+.788*JetPulse)*Pulse;
                FHitResult Hit;
                const bool Floor=W->LineTraceSingleByChannel(Hit,P,P+Down*185.,ECC_Visibility,Filter);
                if (Floor)
                {
                    L=FMath::Clamp(L,.029,FMath::Max(.029,(Hit.Distance-2.)*.01));
                    if (K==0 && Hit.ImpactNormal.Z>.43 && Hit.Distance<155.)
                    {
                        Spray=true;
                        const FVector Contact=Hit.ImpactPoint+Hit.ImpactNormal*5.;
                        FX->Dust.Place(Contact);
                        FX->Splash.Place(Contact);
                    }
                }
                FX->Hub->UpdateInstanceTransform(K,FTransform(Axis,P,FVector(.989)),true,K==1,true);
                FX->Flow->UpdateInstanceTransform(K,FTransform(Axis,P+Down*1.64,FVector(Pulse,Pulse,L)),true,K==1,true);
                FX->Trail[K].Place(P+Down*3.,Axis.Rotator());
                if (FX->Trail[K].Niagara) FX->Trail[K].Niagara->SetWorldScale3D(FVector(.78,.78,FMath::Max(.07,L)));
                if (auto* Light=FX->BootLight[K])
                {
                    Light->SetWorldLocation(P+Down*FMath::Min(13.,L*27.));
                    Light->SetIntensity((13.2f+JetPulse*27.1f)*Pulse*(2.2f-Night));
                }
            }
        }
        FX->Dust.Present(Spray && Rain<.52f);
        FX->Splash.Present(Spray && Wet>.31f);
    }
}
void FSCRiver::ShoeSpray(bool bLanding)
{
    if (!FX || !FX->Step || FX->Sheltered || !Hero || !Hero->GetMesh() || Wet<.33f) return;
    // Bind the burst to the lowest actual shoe, even if the walk cycle changed mid stride.
    FVector A=Hero->GetMesh()->GetSocketLocation(TEXT("ball_l"));
    FVector B=Hero->GetMesh()->GetSocketLocation(TEXT("ball_r"));
    if (A.Z>B.Z) Swap(A,B);
    const FVector Floor=Hero->Feet();
    if (Floor.Y>90. || Floor.Z>430.f || (Floor.Y>-670. && Rain<.2f && Hero->MovementSpeed<213.f)) return;
    const float Size=(bLanding?1.36f:FMath::Clamp(Hero->MovementSpeed*.0021f,.47f,1.077f))*(.63f+.42f*Wet);
    auto WetFoot=[&](FVector P)
    {
        if (FVector::DistSquared2D(P,Floor)>8100.) return;
        P.Z=Floor.Z+1.84f;
        UNiagaraFunctionLibrary::SpawnSystemAtLocation(W,FX->Step,P,Hero->GetActorRotation(),FVector(Size),true,true,ENCPoolMethod::AutoRelease);
    };
    WetFoot(A);
    if (bLanding) WetFoot(B);
}
void FSCRiver::Effects(float Dt)
{
    if (!FX) return;
    if (FX->Inspect && Age>FX->NextAudit)
    {
        FX->NextAudit=Age+1.32f;
        FX->Stats(FX->Rain,Camera);
        float D=1e12f; const FSCVFX::FFeature* Close=nullptr;
        for (auto& F:FX->Static)
        {
            float L=FVector::DistSquared(F.At,Frame.P);
            if (D>L) {D=L;Close=&F;}
        }
        if (Close) FX->Stats(*Close,Camera);
    }
    for (int32 i=0;i<2;++i)
    {
        const int32 Sgn=i?1:-1;
        auto R=Vessel.Rotator();
        R.Yaw-=Sgn*14.f;
        auto P=Vessel.TransformPosition(FVector(1910.f,Sgn*207.f,8.f));
        P.Z=-1937.;
        FX->Prow[i].Place(P,R);
        FX->Prow[i].Present(bShowVessel);
        P=Vessel.TransformPosition(FVector(-2094.f,Sgn*336.f,18.f));
        P.Z=-1939.;
        FX->Wake[i].Place(P,R);
        FX->Wake[i].Present(bShowVessel);
    }
    FX->Check-=Dt;
    if (FX->Check<0 || Frame.bCut)
    {
        FX->Check=.127f;
        FCollisionQueryParams NoBody(SCENE_QUERY_STAT(SCWeatherCover),true,Hero);
        if (Car) NoBody.AddIgnoredActor(Car);
        const FVector P=Frame.P;
        FX->Sheltered=(P.Z>13854. && P.Z<14601. && P.X>1660. && P.X<5410. && P.Y>9080. && P.Y<12500.) || W->LineTraceTestByChannel(P,P+FVector(0,0,5400.f),ECC_Visibility,NoBody) ||
            (P.X<-23100. && P.Y>-2900. && P.Z<2650.) ||
            (P.X>12325 && P.X<13055 && P.Y>472 && P.Y<1650 && P.Z<570.);
        for (auto& F:FX->Static)
        {
            const float D=FVector::Dist(P,F.At);
            F.Present(D<F.Radius*(F.Active?1.14f:1.f));
        }
        FX->Rain.Present(!FX->Sheltered && Rain>.055f);
        if (FX->Rain.Active)
        {
            // Only on a contiguous road surface or exposed pavement, never flying through interiors.
            FVector HitSpot=P+Frame.R.Vector().GetSafeNormal2D()*(Car?656.:379.);
            FHitResult Road;
            bool bDrop=HitSpot.Y>-2500. && HitSpot.Y<24. &&
                W->LineTraceSingleByChannel(Road,HitSpot+FVector(0,0,115.f),HitSpot-FVector(0,0,925.f),ECC_Visibility,NoBody) &&
                Road.ImpactNormal.Z>.968 && Road.ImpactPoint.Z<191.;
            FX->Drops.Present(bDrop);
            if (bDrop) FX->Drops.Place(Road.ImpactPoint+FVector(0,0,1.4f));
        }
        else FX->Drops.Present(false);
    }
    if (FX->Rain.Active)
    {
        auto* System=FX->Rain.Niagara;
        FVector P=Frame.P+FVector(0,0,672.)+Frame.R.Vector().GetSafeNormal2D()*537.;
        FX->Rain.Place(P);
        if (System && FMath::Abs(FX->LastWet-Rain)>.044f)
        {
            System->SetWorldScale3D(FVector(1.,1.,.76f+Rain*.27f));FX->LastWet=Rain;
        }
    }
    if (Car)
    {
        auto To=[this](double A,double B,double C){return Car->GetActorTransform().TransformPosition(FVector(A,B,C));};
        const float M=FMath::Abs(Car->SpeedKmh());
        auto Heading=Car->GetActorRotation();
        FX->Exhaust.Place(To(Car->bUtility?-234:-253,-63,Car->bUtility?59:33),Heading);
        FX->Exhaust.Present(M<27.f);
        for (int32 K=0;K<2;++K)
        {
            FX->Tires[K].Place(To(-164,K?84:-84,11),Heading);
            FX->Tires[K].Present(Wet>.33f && M>21.f && !FX->Sheltered);
            auto MistDirection=Heading;
            MistDirection.Yaw+=K?-12.f:12.f;
            FX->Vapour[K].Place(To(-181,K?81:-81,12),MistDirection);
            FX->Vapour[K].Present(Wet>.49f && M>18.f && !FX->Sheltered);
        }
        if (Car->TouchTime>FX->LastHit && Car->ImpactSpeed>0)
        {
            FX->LastHit=Car->TouchTime;
            const FVector Where=Car->Impact+Car->ImpactNormal*7.;
            const float Size=FMath::Clamp(Car->ImpactSpeed*.00125f,.44f,1.49f);
            if (FX->Spark && Car->ImpactSpeed>163.f) UNiagaraFunctionLibrary::SpawnSystemAtLocation(W,FX->Spark,Where,Heading,FVector(Size));
            if (FX->Grit) UNiagaraFunctionLibrary::SpawnSystemAtLocation(W,FX->Grit,Where,Heading,FVector(Size));
        }
    }
    else
    {
        FX->LastHit=-1.f;FX->Exhaust.Present(false);
        for (auto& Tire:FX->Tires) Tire.Present(false);
        for (auto& Cloud:FX->Vapour) Cloud.Present(false);
    }
}

