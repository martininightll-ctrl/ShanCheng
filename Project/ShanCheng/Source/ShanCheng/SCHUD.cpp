#include "SCRiver.h"
#include "Engine/Canvas.h"
#include "Engine/Texture2D.h"
#include "GameFramework/PlayerController.h"

using namespace SCX;
namespace SCHUD
{
const FLinearColor Silk=FLinearColor::FromSRGBColor(FColor(250,245,227));
const FLinearColor Dim=FLinearColor::FromSRGBColor(FColor(184,202,202));
const FLinearColor Gold=FLinearColor::FromSRGBColor(FColor(255,193,99));
const FLinearColor River=FLinearColor::FromSRGBColor(FColor(119,230,214));
const FLinearColor Coral=FLinearColor::FromSRGBColor(FColor(249,104,68));
static FLinearColor Night(float Opacity=.82f){return FLinearColor(.006f,.015f,.023f,Opacity);}
static FLinearColor Alpha(FLinearColor C,float A){C.A=A;return C;}
struct Ink
{
    FSCRiver& G;
    ASCRiverHUD* HUD;
    float S,W,H;
    Ink(FSCRiver& Scene,ASCRiverHUD* Owner,UCanvas* Canvas):G(Scene),HUD(Owner)
    {
        S=FMath::Min(Canvas->SizeX/1920.f,Canvas->SizeY/1080.f);
        S=FMath::Max(S,.25f);W=Canvas->SizeX/S;H=Canvas->SizeY/S;
    }
    void Box(float X,float Y,float A,float B,FLinearColor C)
    {
        HUD->DrawRect(C,X*S,Y*S,A*S,B*S);
    }
    void Stroke(float X,float Y,float A,float B,FLinearColor C,float T=1.6f)
    {
        HUD->DrawLine(X*S,Y*S,A*S,B*S,C,T*S);
    }
    void Ring(float X,float Y,float Radius,FLinearColor C,float T=1.8f)
    {
        float PX=X+Radius,PY=Y;
        constexpr int32 Steps=24;
        for (int32 I=1;I<=Steps;++I)
        {
            float A=I*2*PI/Steps;
            float NX=X+FMath::Cos(A)*Radius,NY=Y+FMath::Sin(A)*Radius;
            Stroke(PX,PY,NX,NY,C,T); PX=NX;PY=NY;
        }
    }
    void Mark(float X,float Y,float Half,FLinearColor C,bool Filled=false)
    {
        Stroke(X-Half,Y,X,Y-Half,C,2.2f);Stroke(X,Y-Half,X+Half,Y,C,2.2f);
        Stroke(X+Half,Y,X,Y+Half,C,2.2f);Stroke(X,Y+Half,X-Half,Y,C,2.2f);
        if (Filled) Box(X-Half*.41f,Y-Half*.41f,Half*.82f,Half*.82f,C);
    }
    void Crest(float X,float Y,float Sz)
    {
        Box(X,Y,Sz,Sz,FLinearColor::FromSRGBColor(FColor(182,61,37)));
        const float K=Sz/40.f;
        auto Line=[&](float A,float B,float C,float D){Stroke(X+A*K,Y+B*K,X+C*K,Y+D*K,Silk,2.37f*K);};
        Line(8,27,8,15);Line(8,27,32,27);Line(32,27,32,13);Line(20,8,20,26);
        Line(9,33,20,31);Line(20,31,31,33);Line(12,18,16,15);Line(24,15,28,18);
    }
    static float Advance(TCHAR C)
    {
        return C==' '?.39f:C<128?(C=='.' || C==',' || C==':' || C=='/'?.365f:.604f):C==TCHAR(0xb7)?.56f:.977f;
    }
    static float Length(const FString& Label,float Size)
    {
        float X=0.f;for (TCHAR C:Label) X+=Advance(C)*Size;return X;
    }
    void Text(const FString& Label,float X,float Y,float Size,FLinearColor Color=Silk,float Align=0.f,bool Shadow=false)
    {
        if (!G.Font || Size<=0.f) return;
        X-=Length(Label,Size)*Align;
        const float U=G.Cell/G.AtlasSize;
        for (TCHAR Ch:Label)
        {
            const int32* Cell=G.Glyphs.Find(Ch);
            const float Width=Advance(Ch)*Size;
            if (Ch!=' ' && Cell)
            {
                const float U0=(*Cell%G.Columns)*U,V0=(*Cell/G.Columns)*U;
                float Left=(X+(Width-Size)*.5f)*S;
                if (Shadow) HUD->DrawTexture(G.Font,Left+1.1f*S,(Y+2.1f)*S,Size*S,Size*S,U0,V0,U,U,Night(.91f));
                HUD->DrawTexture(G.Font,Left,Y*S,Size*S,Size*S,U0,V0,U,U,Color);
            }
            X+=Width;
        }
    }
    float Key(const FString& K,float X,float Y,float Size=20.f,FLinearColor C=Gold)
    {
        const float A=FMath::Max(Size*1.42f,Length(K,Size)+Size*.77f);
        Box(X,Y,A,Size*1.34f,C);
        Text(K,X+A*.5f,Y+Size*.13f,Size,Night(1.f),.5f);
        return A;
    }
    void Hint(const FString& K,const FString& Action,float X,float Y,float Sz=22.f)
    {
        const float Half=Length(Action,Sz)*.5f+28.f;
        Box(X-Half-16,Y-9,Half*2+32,Sz*1.34f+18,Night(.81f));
        float Z=Key(K,X-Half,Y,Sz*.93f);
        Text(Action,X-Half+Z+13,Y+Sz*.13f,Sz);
    }
    void MenuRow(int32 Id,const FString& Label,float X,float Y,float A,float Size,bool Chosen)
    {
        Box(X,Y,A,Size+22,Chosen?FLinearColor(.16f,.111f,.056f,.92f):Night(.83f));
        if (Chosen) Box(X,Y,4,Size+22,Gold);
        float B=Key(FString::FromInt(Id+1),X+17,Y+8,Size*.89f,Chosen?Gold:Dim);
        Text(Label,X+34+B,Y+10,Size,Chosen?Silk:Dim);
    }
    void Talk()
    {
        const float Mid=W*.5f;
        const bool Choice=G.ChatMode==0 || G.ChatMode==1 || G.ChatMode==-2;
        const bool Long=G.Caption.Len()>29;
        const float Y=H-(Choice?322.f:166.f)-(Long?27.f:0.f);
        const float A=FMath::Clamp(Length(G.Caption,26.f)+78.f,724.f,932.f);
        Box(Mid-A/2,Y-15,A,Long?123:97,Night(.84f));
        Box(Mid-A/2,Y-15,4,Long?123:97,Gold);
        Text(G.Who,Mid-A/2+26,Y,24,Gold);
        if (G.Folks.IsValidIndex(G.Talker) && G.Folks[G.Talker].bStory)
            Text(Str(G.Folks[G.Talker].Info,TEXT("role")),Mid-A/2+152,Y+4,18,Dim);
        const int32 Break=Long?FMath::Min(24,G.Caption.Len()/2+2):G.Caption.Len();
        Text(G.Caption.Left(Break),Mid-A/2+25,Y+36,25.6f);
        if (Long) Text(G.Caption.Mid(Break),Mid-A/2+25,Y+68,25.6f);
        if (Choice)
        {
            Obj J=G.ChatMode==-2?G.Stage(7):G.Job(G.Talker);
            float Top=Y+(Long?118:91);
            MenuRow(0,Str(J,TEXT("yes")),Mid-A/2,Top,A,21,G.Selection==0);
            if (G.ChatMode!=1) MenuRow(1,Str(J,TEXT("no")),Mid-A/2,Top+48,A,21,G.Selection==1);
            int32 K=G.ChatMode==1?1:2;
            MenuRow(K,TEXT("等会儿再聊"),Mid-A/2,Top+48*K,A,21,G.Selection==K);
        }
        else Text(TEXT("E   继续"),Mid+A/2,Y-49,19,Silk,1,true);
    }
    void PositionMark(float Mid,float Top,const Target& T)
    {
        if (T.Type==Option::None) return;
        const FVector P=G.PlayerFeet();
        const float Metres=FVector::Dist(P,T.P)*.01f;
        if (Metres<2.51f) return;
        const float Angle=FMath::FindDeltaAngleDegrees((float)G.Frame.R.Yaw,(float)(T.P-P).Rotation().Yaw);
        const FString Dist=FString::Printf(TEXT("%d m"),FMath::Max(1,FMath::RoundToInt(Metres)));
        const float X=Mid+FMath::Clamp(Angle*2.87f,-283.f,283.f);
        if (!G.Car || G.Challenge<0)
        {
            Box(Mid-303,Top+6,606,1.6f,Alpha(Silk,.26f));
            for (int32 J=-4;J<=4;++J) Box(Mid+J*64,Top+3,1.4f,6.f,Alpha(Silk,.39f));
            Mark(X,Top+6,8,Gold,true);
            if (FMath::Abs(Angle)>98.f) Text(Angle<0?TEXT("<"):TEXT(">"),X+(Angle<0?-19.f:18.f),Top-6,23,Gold,.5f,true);
            const FString Label=T.Type==Option::Lift?T.Text+TEXT("  ")+Dist:Dist;
            Text(Label,X,Top+20,20,Gold,.5f,true);
        }
        if (Metres<155.f || G.Car)
        {
            FVector2D ScreenPoint;
            if (G.PC->ProjectWorldLocationToScreen(T.P+FVector(0,0,G.Car?177.:211.),ScreenPoint,true))
            {
                ScreenPoint/=S;
                if (ScreenPoint.X>72 && ScreenPoint.X<W-72 && ScreenPoint.Y>126 && ScreenPoint.Y<H-152)
                {
                    const float SX=ScreenPoint.X,SY=ScreenPoint.Y;
                    Stroke(SX-14,SY-9,SX,SY,Night(),6);Stroke(SX,SY,SX+14,SY-9,Night(),6);
                    Stroke(SX-14,SY-9,SX,SY,Gold,3.2f);Stroke(SX,SY,SX+14,SY-9,Gold,3.2f);
                    if (G.Car || Metres<38.f) Text(Dist,SX,SY-37,18,Silk,.5f,true);
                }
            }
        }
    }
    void Minimap(const Target& T)
    {
        const float X=W-220.f,Y=H-154.f;
        const float HW=155.f,HH=92.f;
        Box(X-HW-4,Y-HH-4,HW*2+8,HH*2+8,Night(.74f));
        const FVector Player=G.PlayerFeet();
        const FVector F=FRotator(0,G.Frame.R.Yaw,0).Vector(),R=FVector::CrossProduct(FVector::UpVector,F);
        const float Scale=G.Car?.0127f:.029f;
        auto XY=[&](const FVector& P){return FVector2D(FVector::DotProduct(P-Player,R)*Scale,-FVector::DotProduct(P-Player,F)*Scale);};
        auto On=[&](const FVector2D& P){return FMath::Abs(P.X)<HW-6 && FMath::Abs(P.Y)<HH-6;};
        for (const Route& Path:G.Routes)
        {
            bool Foot=Path.bFoot;
            if (Path.Id==TEXT("rail") || (Foot && G.Car)) continue;
            for (int32 I=1;I<Path.P.Num();++I)
            {
                const FVector& P=Path.P[I];
                if (FMath::Abs(P.Z-Player.Z)>880. && G.Car) continue;
                if (FMath::Abs(P.X-Player.X)>16300.) continue;
                const auto A=XY(Path.P[I-1]),B=XY(P);
                if (On(A) && On(B))
                {
                    float Opacity=FMath::Abs(P.Z-Player.Z)>800.?.16f:.59f;
                    FLinearColor C=Path.Id==TEXT("river")?River:Foot?Gold:Dim;
                    Stroke(X+A.X,Y+A.Y,X+B.X,Y+B.Y,Alpha(C,Opacity),Foot?2.3f:G.Car?3.4f:5.4f);
                }
            }
        }
        for (auto* V:G.Cars) if (V!=G.Car)
        {
            auto A=XY(V->GetActorLocation());
            if (On(A) && FMath::Abs(V->GetActorLocation().Z-Player.Z)<1221.) Box(X+A.X-3,Y+A.Y-3,6,6,River);
        }
        if (!G.Car)
        {
            for (int32 I=0;I<G.Done.Num();++I)
            {
                auto A=XY(G.Folks[I].P);
                if (On(A) && FMath::Abs(G.Folks[I].P.Z-Player.Z)<731.) Ring(X+A.X,Y+A.Y,3.8f,Gold,2);
            }
        }
        if (T.Type!=Option::None)
        {
            auto A=XY(T.P);
            A/=FMath::Max(1.,FMath::Max(FMath::Abs(A.X)/(HW-11),FMath::Abs(A.Y)/(HH-11)));
            Mark(X+A.X,Y+A.Y,7.25f,Gold,true);
        }
        Stroke(X-7,Y+7,X,Y-8,Silk,3.8f);Stroke(X,Y-8,X+7,Y+7,Silk,3.8f);
        if (G.Car)
        {
            int32 Speed=FMath::RoundToInt(FMath::Abs(G.Car->SpeedKmh()));
            Text(FString::Printf(TEXT("%03d"),Speed),X+70,Y-HH-68,53,Silk,1,true);
            Text(TEXT("KM/H"),X+148,Y-HH-41,20,Gold,1,true);
            Box(X-HW,Y-HH-6,HW*2*FMath::Clamp(Speed/140.f,0.f,1.f),3,Gold);
        }
    }
#include "SCMidnightUI.inl"
    void World()
    {
        if (G.TrialTime>=0.f)
        {
            const float Y=H-98.f;
            Box(40.f,46.f,263.f,56.f,FLinearColor(.01f,.014f,.021f,.76f));
            Box(60.f,68.f,12.f,12.f,FLinearColor(.94f,.107f,.062f,1.f));
            Text(TEXT("Vanso    试拍中"),90.f,57.f,26.f,Silk);
            Box(40.f,104.f,263.f*FMath::Clamp(G.TrialTime/6.87f,0.f,1.f),3.f,Gold);
            Hint(TEXT("E"),TEXT("结束试拍"),W-169.f,Y,20.f);
            return;
        }
        const int32 Id=G.Current();
        const Obj Task=G.Stage(Id);
        const Target T=G.DestinationHint();
        PositionMark(W*.5f,47.f,T);
        bool Driving=G.Car!=nullptr;
        if (G.LocationTime>0.f || G.Age<7.5f)
        {
            const float Y=Task || G.Challenge>=0?164.f:53.f;
            Crest(62,Y,38);
            Text(G.Area,115,Y+2,29,Silk,0,true);
        }
        if (G.Challenge>=0)
        {
            const auto E=G.Event(G.Challenge);
            Box(60,51,336,90,Night(.71f));
            Box(60,51,4,90,River);
            Text(Str(E,TEXT("title")),79,62,23,River);
            int32 Count=Items(E,TEXT("points")).Num();
            Text(FString::Printf(TEXT("%02d / %02d"),G.Gate,Count),372,62,22,Dim,1);
            Text(G.Watch>=0.f?DisplayTime(G.Watch):TEXT("等待发车"),79,96,29,Silk);
        }
        else if (T.Type!=Option::None)
        {
            FString Title=G.Marker!=-1?TEXT("街区标记"):Str(G.Job(Id),TEXT("title"));
            FString Detail=G.Marker!=-1?T.Text:Str(Task,TEXT("title"));
            if (Task && Str(Task,TEXT("kind"))==TEXT("drive") && G.Marker==-1)
                Title+=FString::Printf(TEXT("   %d / 7"),G.Done[Id]+1);
            float A=FMath::Max(285.f,Length(Detail,23)+50.f);
            Box(60,51,A,90,Night(.72f));Box(60,51,4,90,Gold);
            Text(Title,80,63,20,Gold);
            Text(Detail,80,96,23,Silk);
        }
        if (G.NoticeLeft>0.f)
        {
            float A=FMath::Max(Length(G.Notice,23),Length(G.Secondary,19))+64.f;
            const float Y=128.f;
            Box((W-A)*.5f,Y-13,A,G.Secondary.IsEmpty()?50.f:80.f,Night(.89f));
            Text(G.Notice,W*.5f,Y,23,Silk,.5f);
            Text(G.Secondary,W*.5f,Y+33,19,Gold,.5f);
        }
        if (!Driving && !G.Crossing)
        {
            if (G.Nearby.Type!=Option::None) Hint(TEXT("E"),G.Nearby.Text,W*.5f,H-183);
            if (G.NextCar>=0) Hint(TEXT("F"),TEXT("上车 · ")+Str(ChildAt(G.Play,TEXT("cars"),G.NextCar),TEXT("name")),W*.5f,H-120);
        }
        if (G.bHelp && G.Age<19.f && G.Met.Num()==0 && !Driving)
        {
            Box(60,H-154,620,96,Night(.78f));Box(60,H-154,4,96,Gold);
            Text(TEXT("WASD   走动     Shift   跑     空格   跳     鼠标   看四周"),82,H-138,21,Silk);
            Text(TEXT("E   交谈    F   上下车    TAB   手记    X   午夜来电"),82,H-100,21,Gold);
        }
        else if (!Driving)
        {
            Text(TEXT("TAB   街区手记"),62,H-81,19,Silk,0,true);
            if(!G.bRobot && !G.bRemoteDemo) Text(TEXT("X   午夜来电"),239,H-81,19,Coral,0,true);
        }
        if (G.bRobot && !Driving && !G.Crossing)
        {
            const bool Heat=G.JetRest>0.f;
            const float Fill=Heat?1.f-G.JetRest/4.f:G.JetTimer>0.f?G.JetTimer/3.25f:1.f;
            const FLinearColor Ink=Heat?Gold:River;
            const float Y=H-189;
            Box(60,Y,321,77,Night(.78f));
            Box(60,Y,3,77,Ink);
            Text(TEXT("V01   /   远程驾驶"),78,Y+9,19,River);
            Text(TEXT("B   断开"),359,Y+9,17,Dim,1);
            Text(G.JetTimer>0.f?FString::Printf(TEXT("喷气  %.1f s"),G.JetTimer):G.bJetFall?TEXT("缓降"):Heat?FString::Printf(TEXT("冷却  %.1f s"),G.JetRest):TEXT("长按空格"),78,Y+41,17,Silk);
            Box(188,Y+49,168,6,Night(.95f));Box(188,Y+49,FMath::Clamp(Fill,0.f,1.f)*168,6,Ink);
        }
        else if (G.AtHome() && !Driving)
        {
            Text(G.HasRobot()?TEXT("B    连入 V01     /     E    门旁下楼"):TEXT("在 Vanso 总部完成《第一视角》解锁遥控"),62,H-123,19,River,0,true);
        }
        if (Driving || T.Type!=Option::None) Minimap(T);
    }
    void Journal()
    {
        const float A=1060.f,B=744.f,X=(W-A)/2,Y=(H-B)/2;
        Box(0,0,W,H,Night(.59f));
        Box(X,Y,A,B,Night(.954f));
        Crest(X+46,Y+43,53);
        Text(TEXT("洪崖洞"),X+122,Y+40,34,Silk);
        Text(TEXT("山城   /   街区手记"),X+124,Y+83,16.5f,Dim);
        int32 Total=0;
        for (int32 I=0;I<G.Done.Num();++I) if (!G.Stage(I) && G.Done[I]>=0) ++Total;
        Text(FString::Printf(TEXT("委托   %d / %d       印章   %d / 9"),Total,G.Done.Num(),G.Collected.Num()),X+A-48,Y+53,21,Gold,1);
        const TCHAR* Tabs[]={TEXT("街坊委托"),TEXT("山城印章"),TEXT("驾车计时"),TEXT("操作指南")};
        for (int32 K=0;K<4;++K)
        {
            float Left=X+48+K*168;
            Text(Tabs[K],Left,Y+135,22,K==G.TabPage?Gold:Dim);
            if (K==G.TabPage) Box(Left,Y+167,86,3,Gold);
        }
        Box(X+48,Y+170,A-96,1.5f,Alpha(Dim,.4f));
        const int32 I=G.Selection;
        const float Top=Y+198;
        if (G.TabPage==0)
        {
            for (int32 J=0;J<G.Done.Num();++J)
            {
                Obj Person=G.Folks[J].Info;
                bool Complete=!G.Stage(J) && G.Done[J]>=0;
                float L=Top+J*52.f;
                MenuRow(J,Str(Person,TEXT("name")),X+48,L,438,23,I==J);
                Text(Str(Person,TEXT("role")),X+193,L+13,16.5f,Dim);
                Text(Complete?TEXT("已办好"):G.Stage(J)?TEXT("进行中"):TEXT("去见面"),X+471,L+13,18,Complete?River:Gold,1);

            }
            if (G.Done.IsValidIndex(I))
            {
                auto Q=G.Job(I),Stage=G.Stage(I);
                Text(Str(Q,TEXT("title")),X+557,Top+18,31,Silk);
                Text(Str(G.Folks[I].Info,TEXT("spot")),X+557,Top+72,20,Gold);
                if (Stage)
                {
                    Text(FString::Printf(TEXT("第 %d 步    共 %d 步"),G.Done[I]+1,Items(Q,TEXT("stages")).Num()),X+557,Top+152,18,Dim);
                    Text(Str(Stage,TEXT("title")),X+557,Top+194,25,Silk);
                    Text(Str(Stage,TEXT("way")),X+557,Top+243,21,River);
                    Text(TEXT("确认后优先显示这条委托的方向"),X+557,Top+351,19,Dim);
                }
                else if (G.Done[I]<0)
                {
                    Text(TEXT("街坊有话想跟你摆一摆。"),X+557,Top+184,23,Silk);
                    Text(TEXT("到了跟前，按 E 打招呼。"),X+557,Top+229,22,Dim);
                    Text(TEXT("可同时帮几位街坊办事。"),X+557,Top+349,19,River);
                }
                else
                {
                    Text(TEXT("收下的纪念物"),X+557,Top+194,18,Dim);
                    Text(Str(Q,TEXT("reward")),X+557,Top+235,26,Gold);
                    Text(I==7?TEXT("B    切换机器人与回声电台"):TEXT("再去看看老朋友"),X+557,Top+344,21,River);
                }
            }
        }
        if (G.TabPage==1)
        {
            for (int32 J=0;J<Items(G.Play,TEXT("stamps")).Num();++J)
            {
                Obj Point=ChildAt(G.Play,TEXT("stamps"),J);
                float L=Top+J*50.f;
                MenuRow(J,Str(Point,TEXT("label")),X+48,L,547,21,I==J);
                Text(FString::Printf(TEXT("%d 楼"),Floor(Pos(Point).Z)),X+368,L+12,18,Dim);
                Text(G.Collected.Contains(J)?TEXT("已盖章"):TEXT("未到访"),X+562,L+12,18,G.Collected.Contains(J)?River:Gold,1);
            }
            Crest(X+728,Top+41,105);
            Text(TEXT("走街串巷"),X+676,Top+189,31,Gold);
            Text(TEXT("在九处街景留下自己的脚印。"),X+676,Top+259,20,Silk);
            Text(TEXT("到达标记处按 E 盖章。"),X+676,Top+304,20,Dim);
        }
        if (G.TabPage==2)
        {
            for (int32 J=0;J<G.Best.Num();++J)
            {
                float L=Top+J*102;
                MenuRow(J,Str(G.Event(J),TEXT("title")),X+48,L,598,23,I==J);
                Text(G.Best[J]<=0.f?TEXT("还没有纪录"):DisplayTime(G.Best[J]),X+620,L+11,22,Gold,1);
                Text(J==0?TEXT("沿江东行至桥下，折回西侧再回到起点。"):TEXT("从滨江路西侧进入地下道，跟随路标。"),X+118,L+54,19,Dim);
            }
            Text(TEXT("上车后依次通过路标，越过起点再开始计时。"),X+48,Top+299,23,Silk);
            Text(TEXT("途中按 G 结束挑战，个人纪录会自动保存。"),X+48,Top+351,21,River);
        }
        if (G.TabPage==3)
        {
            const TCHAR* Keys[]={TEXT("W A S D"),TEXT("Shift / 空格"),TEXT("E / 数字键"),TEXT("F"),TEXT("Q"),TEXT("鼠标 / 滚轮"),TEXT("C / V"),
                TEXT("W S / A D"),TEXT("空格 / L / H"),TEXT("T / Y"),TEXT("P"),TEXT("M / F1"),TEXT("R"),TEXT("Esc / F6")};
            const TCHAR* Help[]={TEXT("步行与转向"),TEXT("奔跑与跳跃"),TEXT("互动与选择"),TEXT("上车或下车"),TEXT("切换委托"),TEXT("环视与远近"),TEXT("重置镜头 / 驾驶视角"),
                TEXT("加速倒车与转向"),TEXT("手刹、车灯、喇叭"),TEXT("时段与天气"),TEXT("自由拍照"),TEXT("配乐与界面开关"),TEXT("回到入口或扶正车"),TEXT("返回或退出 / 镜头速度")};
            for (int32 K=0;K<14;++K)
            {
                float A0=X+48+(K/7)*481,B0=Top+10+(K%7)*57;
                Text(Keys[K],A0,B0,21,Gold); Text(Help[K],A0+186,B0,21,Silk);
            }
            Text(TEXT("Home   回家     B   连线或断开 V01     按住空格喷气，松开降落"),X+48,Top+416,18,River);
        }
        Box(X+48,Y+B-77,A-96,1.5f,Alpha(Dim,.39f));
        Text(TEXT("Q   换页      W S   选择      E   确认      数字键   直接选择"),X+48,Y+B-51,19,Silk);
        Text(TEXT("TAB   收起"),X+A-48,Y+B-51,19,Gold,1);
    }
#include "SCLookUI.inl"
    void Other()
    {
        if (G.Panel==Screen::Photo)
        {
            Text(TEXT("取景"),66,55,27,Silk,0,true);
            Text(FString::Printf(TEXT("%.0f°"),G.Frame.Fov),W-68,55,24,Silk,1,true);
            Box((W-1154)*.5f,H-113,1154,53,Night());
            Text(TEXT("WASD   移动    空格 / Ctrl   升降    滚轮   变焦    E   拍摄    F6   镜头速度    F1   隐藏提示    P   返回"),W/2,H-98,21,Silk,.5f);
            return;
        }
        bool Lift=G.Panel==Screen::Lift;
        float X=W/2-261,Y=H/2-158;
        Box(0,0,W,H,Night(.41f));Box(X,Y,522,300,Night(.95f));
        Crest(X+29,Y+28,41);
        Text(Lift?TEXT("观景电梯"):TEXT("游戏选项"),X+89,Y+33,28,Silk);
        if (Lift)
        {
            for (int32 K=0;K<3;++K)
            {
                const auto Stop=ChildAt(G.Play,TEXT("lifts"),K);
                MenuRow(K,FString::Printf(TEXT("%02d 楼      %s"),(int32)Number(Stop,TEXT("id")),*Str(Stop,TEXT("title"))),X+29,Y+90+K*49,464,22,G.Selection==K);
            }
        }
        else
        {
            MenuRow(0,TEXT("继续闲逛"),X+29,Y+90,464,22,G.Selection==0);
            MenuRow(1,(G.bMidnightDemo || G.bRemoteDemo)?TEXT("退出临时试玩"):TEXT("保存进度并退出"),X+29,Y+139,464,22,G.Selection==1);
            MenuRow(2,TEXT("鼠标与镜头    /    F6"),X+29,Y+188,464,22,G.Selection==2);
        }
        Text(TEXT("数字键   选择      E   确认      Esc   返回"),X+31,Y+251,18,Dim);
    }
};
}
void ASCRiverHUD::DrawHUD()
{
    Super::DrawHUD();
    if (!Canvas || !PlayerOwner) return;
    if (auto* Local=Cast<ASCPlayer>(PlayerOwner.Get()))
        if (Local->River && Local->River->bReady) Local->River->Draw(this,Canvas);
}
void FSCRiver::Draw(ASCRiverHUD* HUD,UCanvas* Surface)
{
    if (!Surface || PhotoTime>=0.f) return;
    SCHUD::Ink UI(*this,HUD,Surface);
    if (ViewMenu.Open) {UI.CameraOptions();return;}
    if (Chase.Active())
    {
        static const bool CleanStory=FParse::Param(FCommandLine::Get(),TEXT("SCNoTitles"));
        if (!(bAuto && CleanStory) && (!bHideHUD || Chase.Paused || !Chase.Running())) UI.Midnight();
    }
    else if (!bHideHUD || (!bAuto && Panel!=Screen::World && Panel!=Screen::Photo))
    {
        if (Panel==Screen::World) UI.World();
        else if (Panel==Screen::Talk) UI.Talk();
        else if (Panel==Screen::Journal) UI.Journal();
        else UI.Other();
    }
    if (Black>0.f) UI.Box(0,0,UI.W,UI.H,FLinearColor(0,0,0,Black));
    if (Flash>0.f) UI.Box(0,0,UI.W,UI.H,FLinearColor(1.f,1.f,1.f,Flash));
}

