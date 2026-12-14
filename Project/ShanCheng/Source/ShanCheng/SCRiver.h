#pragma once
#include "SCActors.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "UObject/GCObject.h"
#include "InputCoreTypes.h"

class ACameraActor;
class APostProcessVolume;
class UAudioComponent;
class USoundWaveProcedural;
class ULocalLightComponent;
class USpotLightComponent;
class UDecalComponent;
class UDirectionalLightComponent;
class USkyLightComponent;
class UExponentialHeightFogComponent;
class UMaterialParameterCollectionInstance;
class UInstancedStaticMeshComponent;
class UTexture2D;
class UBoxComponent;
class UNiagaraComponent;
class FSCRiverFilm;
class FSCRiverPhoto;
class FSCVFX;
class FSCWater;
#include "SCMidnight.h"

namespace SCX {
using Obj=TSharedPtr<FJsonObject>;
using List=TArray<TSharedPtr<FJsonValue>>;
inline FString Str(const Obj& J,const TCHAR* Key,const FString& D=FString())
{
    FString S;
    return J && J->TryGetStringField(Key,S) ? S : D;
}
inline double Number(const Obj& J,const TCHAR* Key,double D=0.)
{
    double N=0.;
    return J && J->TryGetNumberField(Key,N) ? N : D;
}
inline bool Flag(const Obj& J,const TCHAR* Key,bool D=false)
{
    bool B=false;
    return J && J->TryGetBoolField(Key,B) ? B : D;
}
inline const List& Items(const Obj& J,const TCHAR* Key)
{
    static const List Empty;
    const List* A=nullptr;
    return J && J->TryGetArrayField(Key,A) ? *A : Empty;
}
inline Obj Child(const Obj& J,const TCHAR* Key)
{
    const Obj* C=nullptr;
    return J && J->TryGetObjectField(Key,C) ? *C : nullptr;
}
inline Obj ChildAt(const Obj& J,const TCHAR* Key,int32 I)
{
    const List& A=Items(J,Key);
    return A.IsValidIndex(I) ? A[I]->AsObject() : nullptr;
}
inline FVector Triple(const List& V,double S=100.)
{
    return V.Num()<3 ? FVector::ZeroVector : FVector(V[0]->AsNumber(),V[1]->AsNumber(),V[2]->AsNumber())*S;
}
inline FVector Pos(const Obj& J,const TCHAR* Key=TEXT("p")) {return Triple(Items(J,Key));}
inline FString GameFile(const FString& Name) {return FPaths::ProjectContentDir()/TEXT("SCData")/Name;}
inline float Ease(float X) {const float F=FMath::Clamp(X,0.f,1.f);return F*F*(3.f-2.f*F);}
inline float Blend(float Dt,float Speed) {return 1.f-FMath::Exp(-Dt*Speed);}
inline int32 Floor(double Z) {return Z>10000. ? 28 : Z>3000. ? 11 : Z>965. ? 4 : 1;}
inline FString DisplayTime(float T)
{
    int32 H=FMath::Max(0,FMath::RoundToInt(T*100.f));
    return FString::Printf(TEXT("%02d:%02d.%02d"),H/6000,(H/100)%60,H%100);
}
struct Route
{
    FString Id;
    TArray<FVector> P;
    TArray<float> Arc;
    float Length=0.f;
    bool bFoot=false;
    void Add(FVector X);
    FVector Get(float Along) const;
    FVector Dir(float Along,float Span=190.f) const;
    float Closest(const FVector& WorldPoint,float& DistSq) const;
};
struct Neighbour
{
    Obj Info;
    ASCRider* Pawn=nullptr;
    UInstancedStaticMeshComponent* Far=nullptr;
    int32 RangeSlot=-1;
    bool bInDistance=false;
    FVector3f Swatch=FVector3f(1.f,1.f,1.f);
    float FarStride=137.f,FarCycle=0.f,FarPeriod=4.8f,FarBlend=0.f;
    int32 Model=0;
    int32 Track=-1;
    int32 Chat=-1,ChatCount=0;
    float CallAfter=0.f;
    float Along=0.f, Pace=0.f, Facing=0.f, Sign=1.f, Pause=0.f, Time=0.f, Idle=0.f, Greeting=0.f;
    float Lane=0.f,Offset=0.f,Speed=0.f,Scale=1.f,FloorShift=0.f;
    FVector P=FVector::ZeroVector;
    bool bWoman=false,bStory=false,bUmbrella=false,bWasSheltered=false;
    int32 Prop=-1,Canopy=0;
    FVector RainCentre=FVector::ZeroVector,RainNormal=FVector::UpVector;
    float CanopyRadius=0.f;
};
struct LaneTransforms
{
    TArray<FTransform> Now,Previous;
};
struct WheelPool : LaneTransforms
{
    UInstancedStaticMeshComponent* Mesh=nullptr;
    TArray<int32> Owner;
    int32 Used=0;
};
struct LampsOnCar
{
    int32 Source=INDEX_NONE;
    USpotLightComponent* Lens[3]={nullptr,nullptr,nullptr};
    float Weight=0.f;
};
struct StreetCar
{
    bool Lit=false;
    double Metres=0.;
    float Brakes=0.f;
    UInstancedStaticMeshComponent* Set=nullptr;
    UBoxComponent* Hull=nullptr;
    int32 Index=-1,Track=-1,Style=0;
    float Along=0.f,Cruise=0.f,Speed=0.f,Length=450.f,Wait=0.f,Scale=1.f,Offset=0.f,Width=189.f;
    bool bHeld=false;
    FVector Last=FVector::ZeroVector;
    FTransform Xform;
};
struct Fixture
{
    FVector P=FVector::ZeroVector,Dir=FVector::DownVector;
    FLinearColor Color=FLinearColor::White;
    float Power=0.f,Radius=0.f,Size=0.f,Inner=0.f,Outer=0.f,Width=0.f,Height=0.f,Distance=0.f;
    float Gain=0.f,Target=0.f,Score=0.f,Priority=1.f,Lumens=-1.f;
    FString Group;
    uint8 Kind=0;
    bool Shadow=false,Always=false;
    ULocalLightComponent* Light=nullptr;
};
struct Voice
{
    UAudioComponent* Component=nullptr;
    USoundWaveProcedural* Buffer=nullptr;
    FString Clip;
    float Left=0.f,Level=1.f,Rate=1.f;
    bool Loop=false;
};
enum class Screen : uint8 {World,Talk,Lift,Journal,Photo,Leave};
enum class Option : uint8 {None,Person,Lift,Use,Stamp,Chat};
struct Target
{
    Option Type=Option::None;
    int32 Id=-1;
    FString Text;
    FVector P=FVector::ZeroVector;
    float Range=0.f;
};
struct View
{
    FVector P=FVector::ZeroVector;
    FRotator R=FRotator::ZeroRotator;
    float Fov=65.f;
    float Focus=500.f,Aperture=4.8f;
    bool bCut=false;
    AActor* Mount=nullptr;
    bool bTranslateOnly=false;
};
// Percentages stay independent of frame time. Mouse deltas are per-frame,
// right-stick values are sampled velocities, and neither scales movement.
struct LookSettings
{
    enum Row : int32 { Mouse, Follow, Center, Photo, Stick, Count };
    static constexpr int32 Step=5;
    static constexpr int32 Low[Count] ={20,50,25,20,20};
    static constexpr int32 High[Count]={300,200,200,300,300};
    static constexpr int32 Initial[Count]={150,100,100,100,150};
    static constexpr const TCHAR* Fields[Count]={TEXT("mouse"),TEXT("follow"),TEXT("recenter"),TEXT("photo"),TEXT("stick")};
    int32 Value[Count];
    LookSettings() {Reset();}
    void Reset() {for (int32 I=0;I<Count;++I) Value[I]=Initial[I];}
    float Rate(Row I) const {return Value[I]*.01f;}
    void Set(int32 I,float N)
    {
        if (I<0 || I>=Count || !FMath::IsFinite(N)) return;
        Value[I]=FMath::Clamp(FMath::RoundToInt(FMath::Clamp(N,float(Low[I]),float(High[I]))/Step)*Step,Low[I],High[I]);
    }
    static float Fraction(int32 I,int32 N) {return float(N-Low[I])/(High[I]-Low[I]);}
};
struct LookPanel
{
    // Shared canvas-space geometry for drawing, clicking and dragging at any aspect ratio.
    static constexpr float Width=962.f,Height=670.f,Top=130.f,Pitch=74.f,RowH=66.f;
    static constexpr float Rail=307.f,Length=460.f,Buttons=565.f,ButtonH=58.f;
    static constexpr float ResetX=48.f,ResetWidth=206.f,SaveX=657.f,SaveWidth=257.f;
    bool Open=false,Dragging=false,WorldPaused=false,Dirty=false,Failed=false,IgnoreDelta=false;
    int32 Row=0,Direction=0,Hot=-1;
    float LastX=-1.f,LastY=-1.f;
    double RepeatAt=0.,SaveAt=0.;
};
struct Control
{
    float Forward=0.f,Right=0.f,MX=0.f,MY=0.f,Zoom=0.f;
    bool Run=false,Jump=false,Hold=false,Brake=false,Switch=false,Talk=false,Back=false,Accept=false;
    bool Lamp=false,Horn=false,Reset=false,Map=false,Next=false,Event=false,Photo=false,Robot=false,Home=false;
    bool Clock=false,Storm=false,Hud=false,Music=false,Recenter=false,Preceding=false,Following=false,SeatView=false;
    bool StoryKey=false,Rear=false,Signal=false;
    float StickX=0.f,StickY=0.f,PointerX=0.f,PointerY=0.f;
    bool Settings=false,Less=false,More=false,Click=false,MouseDown=false,Pointer=false,Confirm=false;
    int32 HeldDirection=0;
    int32 Choice=-1;
};
}

class FSCRiver final : public FGCObject
{
public:
    virtual void AddReferencedObjects(FReferenceCollector& Collector) override {Collector.AddReferencedObjects(Keep);}
    virtual FString GetReferencerName() const override {return TEXT("ShanCheng Local Session");}
    ASCPlayer* PC=nullptr;
    UWorld* W=nullptr;
    ASCRider* Hero=nullptr;
    ACameraActor* Camera=nullptr;
    ASCDrive* Car=nullptr;
    ASCDrive* Crossing=nullptr;
    TArray<TObjectPtr<UObject>> Keep;
    SCX::Obj Data,Play;
    TArray<SCX::Route> Routes;
    TMap<FString,int32> RouteIds;
    TArray<ASCDrive*> Cars;
    TArray<FTransform> Bays;
    TArray<SCX::Neighbour> Folks;
    TArray<SCX::StreetCar> Traffic;
    TMap<UInstancedStaticMeshComponent*,SCX::LaneTransforms> TrafficPoses;
    SCX::WheelPool Rims[3];
    SCX::LampsOnCar PassLamps[5];
    void MotorDetails(float Dt);
    TArray<UDecalComponent*> GarageContact,ShoeContact;
    void ProjectContacts();
    TMap<FName,UInstancedStaticMeshComponent*> Sets;
    TMap<int32,USkeletalMesh*> Bodies;
    TMap<int32,float> Scales;
    FVector Start=FVector::ZeroVector;
    FVector TravelStart=FVector::ZeroVector,TravelEnd=FVector::ZeroVector;
    TArray<FVector> BoardingPath;
    float ApproachTime=0.f;
    float BoardingProgress=-1.f;
    FRotator TravelAngle=FRotator::ZeroRotator;
    float Yaw=0.f,Pitch=-10.f,Zoom=1.f,RecenterTime=0.f,Side=1.f,RideAge=0.f,DriveAge=0.f,Shake=0.f;
    float Age=0.f,HeroStep=0.f,Stall=0.f,Turn=0.f,LastFps=0.f,CarTurn=0.f;
    float Flash=0.f,Black=0.f,LiftTime=-1.f,CameraSide=1.f,Focal=4.f;
    bool bAlight=false,bFirst=true,bFollow=true,bHideHUD=false,bSilent=false,bHelp=true,bReady=false,bLamp=true;
    bool bSnap=false,bCut=false,bAuto=false,bDebug=false,bPhotoHide=false,bExitAsked=false;
    bool bSeatView=false,bInCab=false;
    bool bRobot=false,bGrantV01=false,bRemoteDemo=false;
    int32 CookIndex=INDEX_NONE;
    float SoundTour=-1.f,RepeatTour=0.f,TrialTime=-1.f;
    bool bSampling=false,bTrialRequested=false;
    ASCRider* Pilot=nullptr;
    ASCRider* Relay=nullptr;
    FVector LastPilot=FVector::ZeroVector,LastRobot=FVector::ZeroVector;
    float LastPilotYaw=0.f,LastRobotYaw=0.f,FadeRelay=0.f;
    float JetTimer=0.f,JetRest=0.f,JetStartZ=0.f,JetPulse=0.f;
    bool bJetFall=false;
    void Form(bool Online,bool Announce);
    void ActivateStation(const SCX::Obj& Save);
    void ArchiveStation(const SCX::Obj& Save);
    bool AtHome() const;
    void RelayStep(float Dt);
    void JetStep(float Dt);
    void JetsAfterPose();
    void UnbindJets();
    FDelegateHandle BootPoseUpdate;
    float JetView=0.f;
    bool HasRobot() const {return Done.IsValidIndex(7) && Done[7]>=6;}
    bool InStudio() const {return Hero && PlayerFeet().Z>10000.;}
    void RefreshExhibit();
    FString ExhibitFile() const;
    void BeginTrial();
    void EndTrial();
    bool StartShopDialog(int32 Id);
    float CabYaw=0.f,CabPitch=0.f,CabDelay=0.f,CabZoom=0.f;
    SCX::View Frame,FollowView;
    TWeakObjectPtr<AActor> LateMount;
    FTransform BeforePhysics=FTransform::Identity;
    void SyncView();
    float ArmLength=0.f,ZoomFocus=0.f,PassBias=0.f,CanopyPitch=0.f;
    int32 Passing=INDEX_NONE;
    FVector AimPivot=FVector::ZeroVector;
    SCX::Control Pad;
    SCX::LookSettings Sensitivity;
    SCX::LookPanel ViewMenu;
    bool bViewTest=false;
    FString ViewPath() const;
    void ReadSettings();
    bool SaveSettings();
    void ScaleLook(float Dt);
    bool SettingsStep();
    void OpenSettings();
    void CloseSettings();
    SCX::Screen Panel=SCX::Screen::World;
    SCX::Target Nearby;
    int32 NextCar=-1,Focus=-1,Talker=-1,ChatMode=-1,Marker=-1,Selection=0,Destination=-1,TabPage=0;
    TArray<int32> Done;
    TSet<int32> Collected;
    TSet<int32> Met;
    FString Caption,Who,Notice,Secondary,Area;
    bool bGettingParcel=false;
    float Transfer=-1.f,LeanIn=-1.f,PickupWait=0.f;
    int32 OutfitItem=-1,Receiver=INDEX_NONE,FirstItem=0;
    int32 PropMask=-1;
    float ApproachTimeLeft=0.f;
    FVector ParcelHome=FVector::ZeroVector;
    void HandProp(float Dt);
    float LineLeft=0.f,NoticeLeft=0.f,PoseTimer=0.f,PhotoTime=-1.f,HandTime=0.f,LocationTime=0.f;
    int32 Challenge=-1,Gate=0,PhotoJob=-1;
    float Watch=-1.f;
    TArray<float> Best;
    SCX::View Snapshot;
    FString PhotoPath;
    bool bShot=false;
    FRandomStream RNG{19651228};
    TArray<SCX::Fixture> Lamps;
    UDirectionalLightComponent* Sun=nullptr;
    USkyLightComponent* Sky=nullptr;
    UExponentialHeightFogComponent* Fog=nullptr;
    APostProcessVolume* Grade=nullptr;
    UMaterialParameterCollectionInstance* Weather=nullptr;
    int32 Hour=0,Climate=0;
    float Night=1.f,Wet=.67f,Rain=0.f,Haze=.4f,LastLight=-1.f,LightTimer=0.f;
    float Warm=0.f,SunWeight=1.f,Glow=-1.f;
    int32 Lit=0;
    FVector LastEye=FVector::ZeroVector;
    TArray<SCX::Voice> Channels;
    TMap<FString,TArray<uint8>> PCM;
    TMap<FString,TArray<uint8>> Articulation;
    int32 Shouter=-1;
    float AmbientDelay=8.f,MotorLevel=.01f,CurrentPitch=1.f,AudioTime=0.f,LastImpact=-1.f;
    int32 ShoeIndex=0;
    bool bAudioDriver=false;
    UTexture2D* Font=nullptr;
    TMap<TCHAR,int32> Glyphs;
    float Cell=64.f,AtlasSize=2048.f;
    int32 Columns=32;
    TSharedPtr<FSCRiverFilm> Film;
    TSharedPtr<FSCVFX> FX;
    TSharedPtr<FSCWater> Water;
    void WaterStep(float Dt);
    bool Begin(ASCPlayer* Owner);
    void End();
    void Tick(float Dt);
    void Controls();
    void Draw(ASCRiverHUD* HUD,UCanvas* Canvas);
    bool bMidnightDemo=false,bMidnightPending=false;
    SCNight::Story Chase;
    bool StartMidnight();
    void FinishMidnight();
    void NightBeat(SCNight::Beat Phase);
    void NightStage(int32 Stage,bool Rewind);
    void NightStep(float Dt);
    void NightView(float Dt);
    void NightVoice(int32 Line);
    void NightAudio(float Dt);
    void NightTrack(float Dt);
    void NightSave();
    void ReadState();
    void WriteState();
    void Hint(const FString& Title,const FString& Detail=FString(),float Seconds=3.45f);
    FVector PlayerFeet() const;
    void BuildRoads();
    void Town();
    void WalkTown(float Dt);
    void StreetFlow(float Dt);
    void Parking();
    void Mount();
    void Alight();
    void Ride(float Dt);
    void Move(float Dt);
    void Rescue();
    void Portal(float Dt);
    void Travel(int32 To);
    void FrameStep(float Dt);
    void SetEye(const SCX::View& V);
    void FindNear();
    void Journey(float Dt);
    void Activate();
    void Speak(int32 Id,const SCX::Obj& Line,int32 Mode);
    void Answer(int32 Choice);
    void FinishTalk();
    void Advance(int32 Id);
    int32 Current() const;
    SCX::Obj Job(int32 Id) const;
    SCX::Obj Stage(int32 Id) const;
    SCX::Obj Event(int32 Id) const;
    SCX::Target DestinationHint() const;
    void EventStep(float Dt);
    void TakePhoto(int32 Id);
    void PhotoStep(float Dt);
    TSharedPtr<FSCRiverPhoto> Album;
    bool RequestAlbum();
    bool AlbumPending();
    void Overlay(float Dt);
    void InitLighting();
    void SetWeather(float Dt,bool Immediate=false);
    void LocalLights(float Dt);
    void InspectLight() const;
    void StartAudio();
    void Sound(float Dt);
    void StopSound(int32 Channel);
    float Fire(int32 Channel,const FString& Name,float Volume=1.f,float PitchScale=1.f,bool Loop=false,const FVector* Position=nullptr);
    FTransform Vessel=FTransform::Identity;
    bool bShowVessel=false;
    void StartEffects();
    void Effects(float Dt);
    void ShoeSpray(bool bLanding);
    void FilmBegin();
    void FilmInput(float Dt);
    void FilmView(float Dt);
    void FilmFinish();
};

