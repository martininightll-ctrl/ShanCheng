// Included in SCHUD::Ink. Responsive in the same safe frame as the journal.
void Midnight()
{
    using SCNight::Beat;
    const auto& N=G.Chase;
    const float Mid=W*.5f,Low=H-144.f;
    const FLinearColor Red=FLinearColor::FromSRGBColor(FColor(248,68,49));
    const FLinearColor White=FLinearColor::FromSRGBColor(FColor(255,251,240));
    auto Radio=[&](float X,float Y,float Amplitude,FLinearColor Tint)
    {
        for (int32 I=0;I<33;++I)
        {
            const float K=1.f-FMath::Abs(I-16)/16.6f;
            const float A=2.f+Amplitude*K*(.43f+.25f*FMath::Sin(I*2.18f+G.Age*6.8f)+.26f*FMath::Cos(I*.73f-G.Age*4.42f));
            Box(X+I*5.4f,Y-A,2.5f,2*A,Tint);
        }
    };
    auto Button=[&](float X,float Y,const FString& K,const FString& Label,FLinearColor Tone,float Size)
    {
        float Z=Key(K,X,Y,Size,Tone);
        Text(Label,X+Z+13,Y+.1f*Size,Size,White,0.f,true);
    };
    if (N.Paused)
    {
        Box(0,0,W,H,Night(.65f));
        Box(Mid-312,H*.5f-157,624,314,Night(.9f));
        Box(Mid-312,H*.5f-157,5,314,Red);
        Text(TEXT("暂停通话"),Mid-261,H*.5f-112,37,White);
        Text(TEXT("明天已经死了      /      鱼酥001"),Mid-261,H*.5f-59,22,Dim);
        Button(Mid-261,H*.5f-3,TEXT("1"),TEXT("继续"),River,23);
        Button(Mid-261,H*.5f+46,TEXT("2"),TEXT("离开主线，回到原来的位置"),Dim,23);
        Button(Mid-261,H*.5f+95,TEXT("3"),TEXT("鼠标与镜头    /    F6"),Gold,23);
        return;
    }
    if (N.Phase==Beat::Ring)
    {
        Box(0,0,W,76,Night(.93f)); Box(0,H-76,W,76,Night(.93f));
        const float X=89.f,Y=H*.394f;
        Box(X-26,Y-24,546,347,Night(.84f));
        Box(X-26,Y-24,4,347,Red);
        Text(TEXT("Vanso    /    回声电台"),X+8,Y+5,22,Dim);
        Radio(X+299,Y+23,21,Red);
        Text(TEXT("明天已经死了"),X+7,Y+72,51,White);
        Text(TEXT("来电    2066.12.14    00:01"),X+9,Y+160,26,Coral);
        Text(TEXT("对方使用了你的号码"),X+9,Y+202,22,Dim);
        Button(X+10,Y+260,TEXT("E"),TEXT("接听"),River,24);
        Button(X+220,Y+260,TEXT("Esc"),TEXT("暂停或离开"),Dim,21);
        Text(TEXT("重庆    /    Vanso 总部    28F"),W-77,H-132,21,Silk,1.f,true);
        return;
    }
    if (N.Phase==Beat::End)
    {
        Box(0,0,W,H,Night(.23f));
        Box(89,H-433,715,347,Night(.84f));
        Box(89,H-433,5,347,N.Ending==0?River:Red);
        Text(N.Ending==0?TEXT("结局   01      /      全城通话"):TEXT("结局   02      /      未接来电"),130,H-392,23,N.Ending==0?River:Coral);
        Text(N.Ending==0?TEXT("今晚，重庆有人接听。"):TEXT("屏幕上亮起了你的号码。"),129,H-337,41,White);
        const int32 Heard=(N.Memory&1)+((N.Memory>>1)&1);
        Text(FString::Printf(TEXT("追逐    %.1f 秒      回拨    %d 次      结局    %d / 2"),N.Seconds,N.Retry,Heard),131,H-249,22,Dim);
        Button(132,H-168,TEXT("E"),TEXT("回到街区"),River,24);
        Button(374,H-168,TEXT("R"),TEXT("重玩追逐"),Dim,24);
        return;
    }
    if (N.Phase==Beat::Rewind)
    {
        Box(0,0,W,H,Night(FMath::Min(.62f,.11f+N.Time*.19f)));
        Box(75,84,5,79,Red);
        Text(TEXT("通话中断"),100,78,42,White,0,true);
        Text(FString::Printf(TEXT("回拨  %02d   /   %s"),N.Retry,N.Stage==0?TEXT("Vanso 总部"):N.Stage==1?TEXT("十一楼 · 沧白路"):TEXT("一楼 · 嘉滨路")),103,134,22,Coral,0,true);
        Box(78,H-361,616,143,Night(.89f));
        Text(N.Stage==0?TEXT("按住 Shift 和 W 跑到电梯，靠近后按 E。"):TEXT("鱼酥001 靠近时，按空格留下录音再跑。"),105,H-337,23,Dim);
        Button(106,H-276,TEXT("E"),TEXT("从本层重试"),River,23);
        Button(362,H-276,TEXT("Esc"),TEXT("暂停或离开"),Dim,22);
    }
    else if (N.Running())
    {
        const bool Lure=N.Lock>0.f;
        const bool Prox=N.Gap<550.f && !Lure;
        const FLinearColor Danger=Prox?Red:Dim;
        const FString Goal=N.Stage==0?TEXT("逃进总部电梯"):N.Stage==1?TEXT("赶到观景电梯"):TEXT("接通江边广播");
        const float X=62.f,Y=54.f;
        Box(X,Y,405,110,Night(.826f)); Box(X,Y,4,110,Coral);
        Text(N.Stage==0?TEXT("28F    /    Vanso 总部"):N.Stage==1?TEXT("11F    /    沧白路"):TEXT("01F    /    嘉滨路"),X+25,Y+16,20,Dim);
        Text(Goal,X+23,Y+53,29,White);
        Text(FString::Printf(TEXT("%.0f m"),.01f*FVector::Dist2D(G.Hero->Feet(),N.Course.Last())),X+373,Y+57,23,Gold,1.f);
        Box(W-384,Y,322,111,Night(.836f));
        Text(TEXT("鱼酥001"),W-357,Y+16,23,Lure?River:Danger);
        Text(Lure?TEXT("正在追踪录音"):FString::Printf(TEXT("%.1f m"),.01f*N.Gap),W-89,Y+16,22,Lure?River:Danger,1.f);
        Box(W-357,Y+58,268,4,Alpha(Dim,.23f));Box(W-357,Y+58,268*FMath::Clamp(1.f-N.Gap/1652.f,.018f,1.f),4,Lure?River:Red);
        Text(Lure?TEXT("趁现在跑！"):N.Siren>.69f?TEXT("脚步就在身后"):TEXT("按住 Q 回头看"),W-357,Y+73,18,Dim);
        if (N.Siren>.13f && !Lure)
        {
            for(int32 J=0;J<16;J++)
            {
                const float Fade=(1.-J/16.f)*N.Siren*.195f;
                Box(3.f*J,0,3,H,Alpha(Red,Fade));Box(W-(J+1)*3.f,0,3,H,Alpha(Red,Fade));
            }
        }
        if (!N.bRear && !N.bStation)
        {
            FVector2D P;
            const bool Project=G.PC->ProjectWorldLocationToScreen(N.Beacon+FVector(0,0,105.),P);
            if (Project) P/=S;
            else P=FVector2D(Mid,H*.76f);
            const float Px=FMath::Clamp(float(P.X),90.f,W-90.f);
            const float Py=FMath::Clamp(float(P.Y),204.f,H-314.f);
            Mark(Px,Py,14,Night(1.f));Mark(Px,Py,11,Gold,true);
            Text(N.Index+1==N.Course.Num()?Goal:TEXT("前往"),Px,Py+22,20,Gold,.5f,true);
        }
        if (N.bStation)
        {
            Box(Mid-197,H-298,394,79,Night(.88f));
            Button(Mid-153,H-277,TEXT("E"),N.Stage==0?TEXT("去十一楼 · 沧白路"):N.Stage==1?TEXT("去一楼 · 嘉滨路"):TEXT("按住接通广播"),Gold,25);
            if (N.Stage==2) Box(Mid-197,H-224,394*N.Progress,5,River);
        }
        if (N.Stage==0 || N.Time<4.5f)
        {
            Box(X,H-166,342,94,Night(.861f));
            Text(TEXT("Shift + W    奔跑转弯"),X+19,H-149,22,White);
            Text(TEXT("鼠标    环顾四周       R    重试"),X+20,H-109,18,Dim);
        }
        else Text(TEXT("Esc   暂停       R   本层重试"),X,H-107,19,Silk,0,true);
        Box(W-384,H-170,322,94,Night(.859f));
        Button(W-362,H-152,TEXT("空格"),N.Cool<=0.f?TEXT("留下录音"):FString::Printf(TEXT("%.1f 秒后可用"),N.Cool),N.Cool<=0.f?River:Dim,21);
        Box(W-362,H-101,275,4,Alpha(Dim,.36f));
        Box(W-362,H-101,275*(1.f-N.Cool/6.43f),4,River);
        if (N.Card>0.f)
        {
            FVector2D At;
            if (G.PC->ProjectWorldLocationToScreen(N.Decoy+FVector(0,0,99.),At))
            {
                At/=S;
                for (int32 J=0;J<3;J++) Ring(At.X,At.Y,18.f+J*15.f+23.f*(1.6f-N.Card),Alpha(River,FMath::Min(.83f,N.Card)),2.2f);
            }
        }
    }
    else
    {
        Box(0,0,W,67,Night(.94f)); Box(0,H-67,W,67,Night(.94f));
        Text(TEXT("明天已经死了    /    洪崖洞"),61,21,20,Dim);
        if (N.Phase==Beat::Call || N.Phase==Beat::Eleven || N.Phase==Beat::River || N.Phase==Beat::Finale)
            Text(TEXT("E   跳过      Esc   暂停"),W-56,21,19,Dim,1.f);
        if (N.Phase==Beat::Call && N.VO==2)
        {
            Text(TEXT("2066    /    12    /    14"),Mid,H*.39f,43,White,.5f,true);
            Text(TEXT("重庆     ·     最后一通电话"),Mid,H*.39f+69,24,Silk,.5f,true);
        }
        if (N.Phase==Beat::LastCall && N.Ready)
        {
            Box(Mid-349,H-400,698,188,Night(.92f));Box(Mid-349,H-400,698*N.FinalCount*.1f,4,Red);
            Text(FString::Printf(TEXT("接通哪一边？      %.1f"),N.FinalCount),Mid,H-374,26,Silk,.5f);
            Button(Mid-312,H-311,TEXT("1"),TEXT("让整座城市回答"),River,24);
            Button(Mid+22,H-311,TEXT("2"),TEXT("切断未来的电话"),Coral,24);
            Text(TEXT("也可以按 E 接通或 F 挂断"),Mid,H-251,18,Dim,.5f);
        }
    }
    if (N.SpeakLeft>0.f && !N.Sub.IsEmpty())
    {
        const float Wide=FMath::Max(430.f,Length(N.Sub,27.f)+85.f);
        const float Y=Low-(N.Running()?17.f:14.f);
        Box(Mid-Wide*.5f,Y-17.f,Wide,96.f,Night(.898f));
        const FLinearColor Tint=N.Speaker==TEXT("鱼酥001")?Coral:N.Speaker==TEXT("回声电台")?River:Gold;
        Text(N.Speaker,Mid,Y-4.f,19,Tint,.5f);
        Text(N.Sub,Mid,Y+30,27.f,White,.5f);
    }
}
