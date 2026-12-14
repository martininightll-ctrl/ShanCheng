#include "SCRiver.h"
#include "Camera/CameraActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/StaticMesh.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

// A small off-axis radiance buffer for the distant bank. Lumen handles the
// specular lobe and foreground. This pass carries emissive architectural
// detail outside the screen-space trace and Lumen Scene radius.
class FSCWater
{
public:
    USceneCaptureComponent2D* Lens=nullptr;
    UMaterialInstanceDynamic* Surface=nullptr;
    FTransform Previous;
    float Pending=1.f, Aperture=0.f, LastNight=-1.f, Current=0.f;
    bool bArmed=false;
    static FLinearColor ToVector(const FVector& V) {return FLinearColor(V.X,V.Y,V.Z,1.f);}
    void Init(FSCRiver& G)
    {
        if (FParse::Param(FCommandLine::Get(),TEXT("SCNoMirror"))) return;
        auto* Image=NewObject<UTextureRenderTarget2D>(G.Camera);
        Image->ClearColor=FLinearColor::Black;
        Image->AddressX=TA_Clamp;
        Image->AddressY=TA_Clamp;
        Image->Filter=TF_Bilinear;
        Image->InitCustomFormat(960,540,PF_FloatRGBA,true);
        Image->UpdateResourceImmediate(true);
        G.Keep.Add(Image);
        Lens=NewObject<USceneCaptureComponent2D>(G.Camera);
        G.Keep.Add(Lens);
        Lens->bCaptureEveryFrame=false;
        Lens->bCaptureOnMovement=false;
        Lens->bAlwaysPersistRenderingState=false;
        Lens->bUseRayTracingIfEnabled=false;
        Lens->LODDistanceFactor=2.35f;
        Lens->TextureTarget=Image;
        Lens->CaptureSource=SCS_SceneColorHDRNoAlpha;
        Lens->PrimitiveRenderMode=ESceneCapturePrimitiveRenderMode::PRM_UseShowOnlyList;
        auto& Flags=Lens->ShowFlags;
        Flags.SetLighting(false);
        Flags.SetDynamicShadows(false);
        Flags.SetFog(false);
        Flags.SetVolumetricFog(false);
        Flags.SetAtmosphere(false);
        Flags.SetCloud(false);
        Flags.SetScreenSpaceReflections(false);
        Flags.SetLumenGlobalIllumination(false);
        Flags.SetLumenReflections(false);
        Flags.SetMotionBlur(false);
        Flags.SetTranslucency(false);
        Flags.SetPostProcessing(false);
        Flags.SetAntiAliasing(false);
        int32 Tiles=0;
        for (TActorIterator<AActor> A(G.W);A;++A)
        {
            UStaticMeshComponent* C=Cast<UStaticMeshComponent>(A->GetRootComponent());
            if (!C || !C->GetStaticMesh()) continue;
            const FString Key=C->GetStaticMesh()->GetName();
            if (Key.StartsWith(TEXT("SM_Jialing_0")))
            {
                if (!Surface)
                {
                    Surface=UMaterialInstanceDynamic::Create(C->GetMaterial(0),G.Camera);
                    G.Keep.Add(Surface);
                    Surface->SetTextureParameterValue(TEXT("BankImage"),Image);
                }
                C->SetMaterial(0,Surface);
                ++Tiles;
            }
            else if (C->Bounds.SphereRadius>285.f && C->Bounds.Origin.Z+C->Bounds.BoxExtent.Z>-1940.f &&
                     C->Bounds.Origin.Y-C->Bounds.BoxExtent.Y<40000.f)
            {
                Lens->ShowOnlyComponent(C);
            }
        }
        Lens->RegisterComponent();
        Lens->SetComponentTickEnabled(false);
        UE_LOG(LogTemp,Display,TEXT("SC Jialing reflection at %dx%d. Water panels %d. Bank meshes %d"),Image->SizeX,Image->SizeY,Tiles,Lens->ShowOnlyComponents.Num());
    }
    void Step(const SCX::View& View,float Night,float Dt)
    {
        if (!Surface) return;
        const FVector Forward=View.R.Vector();
        const float Bank=View.P.Y;
        const bool bInView=(Bank<-1540.f || (Bank<2600.f && Forward.Y<-.18f) ||
             (View.P.Z>1940.f && Forward.Y<-.22f)) && View.P.Z>-1950.f && View.R.Pitch<36.;
        Pending+=Dt;
        const float Show=bInView?1.f:0.f;
        const float Next=View.bCut?Show:FMath::FInterpConstantTo(Current,Show,Dt,3.9f);
        if (FMath::Abs(Current-Next)>.0001f)
        {
            Current=Next;
            Surface->SetScalarParameterValue(TEXT("BankWeight"),Next);
        }
        if (!bInView) return;
        // Mirror in the actual river plane (elevation 168 m). Reproject into
        // the *last captured* camera to support sub-frame view changes.
        const FVector Mirror(View.P.X,View.P.Y,-3900.-View.P.Z);
        const FRotator Angle(-View.R.Pitch,View.R.Yaw,-View.R.Roll);
        const float Turn=Previous.GetRotation().AngularDistance(Angle.Quaternion());
        const double Distance=FVector::DistSquared(Previous.GetLocation(),Mirror);
        const bool bShifted=Turn>.012f || Distance>1250. || FMath::Abs(Aperture-View.Fov)>.3f;
        if (bArmed && !View.bCut && Turn<.092f && Distance<8.e4 && Pending<.7f &&
            (!bShifted || Pending<.138f) && FMath::Abs(LastNight-Night)<.065f) return;
        Pending=0.f;
        LastNight=Night;
        bArmed=true;
        Aperture=View.Fov;
        Previous=FTransform(Angle,Mirror);
        const float Tan=FMath::Tan(FMath::DegreesToRadians(.5f*View.Fov))*1.32f;
        Lens->FOVAngle=2.f*FMath::RadiansToDegrees(FMath::Atan(Tan));
        Lens->SetWorldLocationAndRotation(Mirror,Angle);
        const FRotationMatrix Basis(Angle);
        Surface->SetVectorParameterValue(TEXT("BankEye"),ToVector(Mirror));
        Surface->SetVectorParameterValue(TEXT("BankLook"),ToVector(Basis.GetUnitAxis(EAxis::X)));
        Surface->SetVectorParameterValue(TEXT("BankSide"),ToVector(Basis.GetUnitAxis(EAxis::Y)*(.5/Tan)));
        Surface->SetVectorParameterValue(TEXT("BankRise"),ToVector(Basis.GetUnitAxis(EAxis::Z)*(-.5*16./9./Tan)));
        Lens->CaptureScene();
    }
};

void FSCRiver::WaterStep(float Dt)
{
    if (!Water)
    {
        Water=MakeShared<FSCWater>();
        Water->Init(*this);
    }
    if (auto* Tour=Sets.FindRef(TEXT("Move_Ship"));Tour && Tour->GetInstanceCount()>0)
    {
        // Closed, constant speed reach in the surveyed river. Both bends clear
        // the berths and the actual bridge pier; no jump at either end.
        constexpr double X0=-24300.,X1=32600.,Y0=-21640.,R=6230.,StraightMetres=X1-X0,BendArc=UE_DOUBLE_PI*R;
        double S=FMath::Fmod(6940.+Age*326.,2.*(StraightMetres+BendArc));
        FVector Loc;double YawAngle;
        if (S<StraightMetres) {Loc=FVector(X1-S,Y0+R,0);YawAngle=180.;}
        else if ((S-=StraightMetres)<BendArc)
        {
            double A=S/R;
            Loc=FVector(X0-R*FMath::Sin(A),Y0+R*FMath::Cos(A),0);
            YawAngle=180.+FMath::RadiansToDegrees(A);
        }
        else if ((S-=BendArc)<StraightMetres) {Loc=FVector(X0+S,Y0-R,0);YawAngle=0.;}
        else
        {
            double A=(S-StraightMetres)/R;
            Loc=FVector(X1+R*FMath::Sin(A),Y0-R*FMath::Cos(A),0);
            YawAngle=FMath::RadiansToDegrees(A);
        }
        Loc.Z=-1955.1+6.82*FMath::Sin(Age*.891)+2.81*FMath::Cos(Age*1.534);
        Vessel=FTransform(FRotator(.178*FMath::Cos(Age*.812f),YawAngle,.39*FMath::Sin(Age*.769f)),Loc);
        Tour->UpdateInstanceTransform(0,Vessel,true,false,false);
        bShowVessel=FVector::DistSquared(Loc,Frame.P)<FMath::Square(72300.);
        if (auto* Surface=Water->Surface)
        {
            const FVector X=Vessel.GetUnitAxis(EAxis::X);
            Surface->SetVectorParameterValue(TEXT("ShipCenter"),FLinearColor(Loc.X,Loc.Y,Loc.Z,1.f));
            Surface->SetVectorParameterValue(TEXT("ShipHeading"),FLinearColor(X.X,X.Y,0.f,0.f));
        }
    }
    Water->Step(Frame,Night,Dt);
}

