"""A small chorus for the Hongyadong vertical slice. All characters and requests are fictional."""
from routes import *
# Origins on walkable surfaces. Story and HUD share the same coordinates, labels and spoken captions.
def pavement(x,y):return [x,y,walk_top(x,y)]
def bank(x,offset=1.66):return [x,towpath(x)+offset,kerb(x)]
def upper(x,y):return [x,y,up_floor(x,y)]
def gallery(x,y=16.28):return [x,y,12.5]
def people():
    return [
        dict(name='罗师傅',role='棒棒',model=13,p=pavement(114.61,-1.30),yaw=-136,decor='pole',scale=1.,spot='一楼 · 百货铺外'),
        dict(name='燕姐',role='火锅店老板',model=17,p=[126.8,9.12,.34],yaw=-94,decor='apron',scale=1.018,spot='一楼 · 石拱门里'),
        dict(name='梁婆婆',role='老街坊',model=14,p=upper(89.0,60.58),yaw=18,decor='elder',scale=1.013,spot='十一楼 · 广场'),
        dict(name='周岚',role='上班族',model=16,p=gallery(119.5,17.16),yaw=-122,decor='book',scale=.998,spot='四楼 · 风味街'),
        dict(name='阿满',role='外卖骑手',model=23,p=pavement(102.94,-5.34),yaw=61,decor='bike',scale=1.016,spot='一楼 · 电梯外路边')]
def voice(person,text,mood=''):
    return dict(speaker=person,text=text,mood=mood)
def talk(title,who,line,spot=None):
    return dict(title=title,who=who,kind='talk',p=people()[who]['p'],radius=3.35,reply=voice(who,line),way=spot or people()[who]['spot'])
def use(title,pt,line,way,kind='use',radius=2.5,**opts):
    return dict(title=title,p=pt,kind=kind,radius=radius,reaction=line,way=way,**opts)
def drive(title,pt,way):
    return use(title,list(map(float,pt)),'经过路标',way,'drive',12.65)
def quests():
    return [
    dict(title='扁担的另一头',offer=voice(0,'幺儿，搭把手嘛。竹筐里头那包花椒，帮我带给拱门里头的燕姐，要得不？'),
        yes='要得，我给你送去',no='您这担子有好重嘛？',
        aside=voice(0,'轻的时候几十斤，重起来呀，走这几步梯坎都要歇两回。'),
        accepted=voice(0,'拿稳哈，纸包包莫打湿了。她欠我一碗冰粉，你帮我催一哈。'),
        reminder=voice(0,'燕姐就在那道石拱门里头。送到了，记得回来给我说一声。'),
        thanks=voice(0,'冰粉我收到了。你这一趟跑得巴适，来，坐到歇口气。'),
        idle=voice(0,'我这根棒棒，跟到我跑了半辈子。莫看它旧，用起顺手得很。'),
        reward='罗师傅的竹编结',stages=[
         use('取走竹筐里的花椒',pavement(115.48,-.79),'拿到了干花椒，纸包上还缠着红绳。','就在罗师傅身旁',prop='pepper'),
         talk('把花椒交给燕姐',1,'哎呀，香得很！他是不是又在念冰粉？给，帮我把这碗带回去。'),
         talk('给罗师傅捎一碗冰粉',0,'硬是安逸！我就晓得燕子不会忘。这个竹编结送给你。')]),
    dict(title='楼上的那一桌',offer=voice(1,'四楼有个妹儿等到起的，菜都齐了，偏偏漏了一罐油碟。你帮我送上去嘛。'),
        yes='我跑一趟四楼',no='你们锅底辣不辣哟？',
        aside=voice(1,'你说微辣我就少舀一勺。哪晓得隔壁那桌，说少一勺也遭不住。'),
        accepted=voice(1,'她叫周岚，手头抱本书。走外头的梯坎也要得，坐电梯也要得。'),
        reminder=voice(1,'四楼风味街，挨到栏杆那边。你喊一声周岚，她就晓得了。'),
        thanks=voice(1,'下回带朋友来，给你们留靠窗那桌，吃起火锅看江景。'),
        idle=voice(1,'起雾的时候别个看不清江，我就看得到你们几个老熟人。'),
        reward='燕姐的老油碟方子',stages=[
         talk('给周岚补送油碟',3,'多谢哈！她连小米辣都分开装的。等哈，帮我带句话。'),
         talk('告诉燕姐多留两个座位',1,'好，两个位子，我给她留起。你跑得快，等哈给你加盘酥肉。')]),
    dict(title='江水里头的灯',offer=voice(2,'小时候我在江边数灯，一盏照到水里就变两盏。你帮我照张相，好不好嘛？'),
        yes='您等我，我去拍',no='以前这里也是这么亮吗？',
        aside=voice(2,'那个时候哪有恁个多灯哟，一家有一盏，隔老远都认得到。'),
        accepted=voice(2,'坐电梯下一楼，过了马路，背靠江水，朝吊脚楼拍。'),
        reminder=voice(2,'你到对面栏杆那点，把楼和灯一起装进去。慢慢来，不慌。'),
        thanks=voice(2,'我都看了好几遍了。下次把我也照进去嘛。'),
        idle=voice(2,'晚上江风吹起凉快得很，我就爱在这个坝子头转。'),
        reward='梁婆婆的江景明信片',stages=[
         use('在江边拍一张吊脚楼',bank(95.54,1.44),'照片已放进相册。带回去给梁婆婆看看。','一楼 · 过斑马线到江边','photo',6.3,aim=[107.33,17.12,18.328],fov=87.),
         talk('回广场给梁婆婆看照片',2,'对头，就是这个角度。你看这个窗子，亮得好像我小时候那盏灯。')]),
    dict(title='一张旧车票',offer=voice(3,'我弄掉了个红色卡套，里面有张老车票。你从楼下上来的，看见没得？'),
        yes='我沿路帮你找',no='车票还留着做啥子？',
        aside=voice(3,'那是我第一天上班坐的那趟车，卡上写的日期，我一直都记得到。'),
        accepted=voice(3,'刚才我在江边坐了一阵，又到石拱门那边买了碗凉面。'),
        reminder=voice(3,'你问哈楼下骑手阿满嘛。他给我打过电话，我没接到。'),
        thanks=voice(3,'我把它夹到书里了。以后这张车票就当个书签。'),
        idle=voice(3,'你看上头是马路，走到底下又是马路。第一次来，我也绕晕过。'),
        reward='压花车票',stages=[
         talk('到一楼向阿满打听卡套',4,'是不是红的那个？我看见了，就在江边那张木凳脚底下。'),
         use('从木凳旁捡起红卡套',bank(63.78,1.42),'卡套里有一张纸票，边角已经磨白。','一楼 · 江边长凳','use',2.88,prop='ticket'),
         talk('把卡套还给周岚',3,'找到了！这张纸票我还以为再也看不到了。谢谢你哈。')]),
    dict(title='跑一趟回头路',offer=voice(4,'送餐最怕走错层。我想试一条从江边绕回来的路。你开车帮我跑一圈嘛。'),
        yes='车交给我，我来试',no='这里头啷个认路？',
        aside=voice(4,'先问清楚对方在哪条路，门牌号放后头。你要是光问几楼，容易找错。'),
        accepted=voice(4,'开到前头往右边下，顺到弯弯绕回来。到了江边就找地方停车。'),
        reminder=voice(4,'顺到路标开一圈就行。慢慢来，看到前头有行人就让一哈。'),
        thanks=voice(4,'路线记得清清楚楚，下一单我心头就有底了。'),
        idle=voice(4,'我才送完一单。你要是想兜风，路边那台车还在。'),
        reward='阿满的骑行扣',stages=[])
    ]
def driving_routes(w,jobs):
    network={f['id']:f['points'] for f in w.reroutes}
    orient=network['east']
    jobs[4]['stages']=[
        drive('开车向东经过石拱门', [166.1,y0(166.1),low(166.1)],'上车后沿江往东'),
        drive('靠右走回转道',orient[45],'沿地面岔路前行'),
        drive('经过桥下联络道',orient[128],'沿右侧回转道'),
        drive('沿弯道绕过最东端',orient[189],'弯前减速'),
        drive('沿江边车道向西开',orient[266],'回到江边'),
        drive('并回嘉陵江滨江路',orient[-14],'沿江向西'),
        drive('驶回人行横道前', [136.6,y1(136.6),low(136.6)],'到路边停车'),
        talk('停车后找阿满交差',4,'要得！我晓得从哪点转弯了。你看嘛，跑熟了就不怕走错层。')]
    # Optional repeatable time trial. Clock starts only after crossing the first road gate.
    road=[]
    for x in [148.,184.]:road.append([x,y0(x),low(x)])
    road+=[orient[i] for i in [38,86,145,180,204,254,311,357]]
    for x in [139.,73.,2.,-77.,-151.,-218.,-272.,-301.]:road.append([x,y1(x),low(x)])
    road.append([-312.,(y1(-312)+y0(-312))*.5,low(-312.)])
    for x in [-282.,-230.,-161.,-99.,-21.,51.,110.]:road.append([x,y0(x),low(x)])
    for kind,points in [('嘉滨折返',road)]:
        w.play['circuit']=dict(title=kind,points=points,radius=8.75)
    w.play['drives']=[
        dict(title='地下道穿行',points=network['bore_in'][::42]+network['bore_out'][::42]+[network['bore_out'][-1]],radius=8.2),
    ]
def stamps():
    return [
        ('灯下石门',[126.72,2.79,.34]),('巴渝梯坎',gallery(138.0,14.915)),('川味市集',gallery(61.45,16.42)),
        ('沧白老街',upper(36.4,56.38)),('江上来风',bank(31.59,1.416)),('湿石青苔',pavement(-23.76,-3.42)),
        ('观景平台',upper(144.23,60.44)),('夜渡嘉陵',[-14.58,-94.735,-17.622]),('小巷烟火',pavement(49.18,-2.54))]
def street_chats():
    return [voice(id,line) for id,line in [
       (6,'你要去沧白路嗦？坐观景电梯上十一楼。'),(5,'底下是嘉滨路，走对头了。'),
       (6,'哎呀，风把伞都要吹翻了。'),(7,'莫慌，先看车，再过马路。'),
       (6,'四楼有好吃的，你跟到香味走嘛。'),(5,'过了马路，回头看这片吊脚楼，安逸得很。'),
       (6,'刚刚下过雨，梯坎有点滑，慢点走哈。'),(7,'买点麻花带回去嘛。热的才香。'),
       (5,'你也来看江啊？我天天都从这边过。'),(6,'这边的灯要亮起来了，等一哈嘛。'),
       (7,'上面那个坝子宽，好坐。'),(5,'这条街有点长，走累了就歇会儿。')]]
def extra_chats():
    return [voice(i,t) for i,t in [
       (5,'小面端久了手酸，顶到脑壳上，两只手还可以跳舞。'),
       (6,'我这条鱼怕水得很，一到江边，就喊我背起跑。'),
       (6,'芝麻酥才烤好，拿轻点哈，一捏就掉渣。'),
       (6,'要喝冰的嗦？冰柜里头有，自己拿嘛。'),
       (5,'吃小面嗦？放好多海椒？'),
       (5,'二两小面，脑壳顶上拌！'),
       (6,'你看嘛，重庆的鱼都晓得爬坡！'),
       (5,'把小面顶稳了，楼梯都可以当舞台。'),
       (6,'等到天一黑，鱼灯一亮，嘉陵江就多颗星星。')]]
def add_story(w):
    people0=people();jobs=quests()
    driving_routes(w,jobs)
    w.play.update(neighbours=people0,jobs=jobs,stamps=[dict(label=title,p=pt) for title,pt in stamps()],chats=street_chats())
    w.play['hero']=dict(name='回声电台',bio='为江边的声音做一张专辑。')
    w.play['title']='山城 · 洪崖洞'
    w.play['ambience']=[voice(i,t) for i,t in [
        (1,'新炸的酥肉，端出去哈！'),(0,'借过一哈，当心脚底下。'),
        (6,'哎，等我哈，我要拍张照。'),(4,'到了到了，就在电梯外头。'),
        (5,'你看嘛，船过来了！'),(7,'那边有个位子，走嘛。'),
        (3,'好，我马上下来。就是这边嘛。'),(2,'这边来，坐到摆会儿龙门阵。')]]
    take_list=[]
    def assign(d):
        if isinstance(d,list):
            for a in d:assign(a)
        elif isinstance(d,dict):
            if 'text' in d and 'speaker' in d:
                h=hashlib.sha1((str(d['speaker'])+'|'+d['text']+'|'+d['mood']).encode('utf8')).hexdigest()[:11]
                d['clip']='cq_'+h
                take_list.append(d.copy())
            else:
                for a in d.values():assign(a)
    assign(w.play)
    more=extra_chats()
    assign(more)
    w.play["chats"].extend(more)
    import vstory
    vstory.add(w,assign)
    record=dict(dialect='zh-chongqing',source='Original fictional script, offline synthesis',voices=take_list)
    (assets/'Speech/Script.json').write_text(json.dumps(record,ensure_ascii=False,indent=1),encoding='utf8')
    print('local dialogue',len(take_list),'lines',sum(len(v['text']) for v in take_list),'characters',flush=True)
if __name__=='__main__':
    w=World('story')
    previous=json.loads((stage/'street/manifest.json').read_text(encoding='utf8'))
    w.reroutes=previous['traffic'];w.play=previous['play']
    add_story(w);w.save()

