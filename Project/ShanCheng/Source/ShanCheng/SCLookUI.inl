// Included in SCHUD::Ink. The same 1080p safe frame is used for hit testing.
void CameraOptions()
{
    using L=LookSettings;
    using U=LookPanel;
    const auto& M=G.ViewMenu;
    const float X=.5f*(W-U::Width),Y=.5f*(H-U::Height);
    const float A=U::Width;
    const TCHAR* Name[]={TEXT("鼠标转速"),TEXT("镜头跟随"),TEXT("行车回正"),TEXT("拍照移速"),TEXT("右杆转速")};
    const TCHAR* Note[]={
        TEXT("步行、驾驶、遥控和拍照时，用鼠标转动视角的速度"),
        TEXT("移动和转向时，镜头跟随人物、车辆和机器人的速度"),
        TEXT("驾驶时，环视后镜头回到车头方向的速度"),
        TEXT("自由取景时，镜头前后、左右移动和升降的速度"),
        TEXT("用右杆环视的速度，与鼠标分开")};
    Box(0,0,W,H,Night(.52f));
    Box(X-8,Y+8,A+16,U::Height+8,Night(.21f));
    Box(X,Y,A,U::Height,Night(.97f));
    Box(X+48,Y+39,5,35,Gold);
    Text(TEXT("鼠标与镜头"),X+70,Y+36,35);
    Text(TEXT("100% 为原速度"),X+A-48,Y+47,21,River,1);
    Text(Note[M.Row],X+49,Y+89,21,Dim);
    for (int32 I=0;I<L::Count;++I)
    {
        const bool Active=I==M.Row;
        const FLinearColor Tint=Active?Gold:River;
        const float T=Y+U::Top+U::Pitch*I;
        const float Z=T+U::RowH*.5f;
        const float RailX=X+U::Rail;
        const float Fill=L::Fraction(I,G.Sensitivity.Value[I])*U::Length;
        const float Normal=RailX+U::Length*L::Fraction(I,100);
        Box(X+48,T,A-96,U::RowH,Active?FLinearColor(.094f,.066f,.035f,.94f):FLinearColor(.017f,.035f,.044f,.91f));
        if (Active) Box(X+48,T,4,U::RowH,Gold);
        Text(FString::Printf(TEXT("%02d"),I+1),X+72,Z-10,20,Active?Gold:Dim);
        Text(Name[I],X+130,Z-14,26,Silk);
        if (I==L::Stick) Text(TEXT("RS"),X+246,Z-10,18,Dim);
        Box(RailX,Z-3,U::Length,6,Alpha(Dim,.21f));
        Box(RailX,Z-3,Fill,6,Alpha(Tint,Active?1.f:.77f));
        Box(Normal-1,Z-9,2,18,Alpha(Silk,.58f));
        const float HandleX=RailX+Fill;
        Box(HandleX-6,Z-12,12,24,Tint);
        Box(HandleX-1,Z-7,2,14,Night(.77f));
        Text(FString::Printf(TEXT("%d%%"),G.Sensitivity.Value[I]),X+A-71,Z-15,27,Active?Gold:Silk,1.f);
    }
    Text(TEXT("W S   选择       A D   或滚轮改变速度       按住左键滑动"),X+49,Y+515,20,Dim);
    const auto Button=[&](float Left,float Size,const FString& K,const FString& CaptionText,int32 Index)
    {
        const FLinearColor Tint=Index==0?Dim:River;
        const bool Active=M.Hot==Index;
        const float B=Y+U::Buttons;
        Box(X+Left,B,Size,U::ButtonH,Alpha(Tint,Active?.37f:.13f));
        if (Active) Box(X+Left,B+U::ButtonH-3,Size,3,Tint);
        float Offset=Key(K,X+Left+19,B+15,21,Tint);
        Text(CaptionText,X+Left+Offset+34,B+17,22,Active?Silk:Tint);
    };
    Button(U::ResetX,U::ResetWidth,TEXT("R"),TEXT("全部还原"),0);
    Button(U::SaveX,U::SaveWidth,TEXT("Esc"),TEXT("保存并返回"),1);
    if (M.Failed) Text(TEXT("保存未完成，本次可用"),X+453,Y+584,20,Coral,.5f);
}

