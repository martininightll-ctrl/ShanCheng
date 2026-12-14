"""A fictional employer in the existing office block facing Cangbai Rd.
The pop-up exhibition is recorded using game sounds, with no device capture.
"""
from craft import Frame
from routes import up_floor
ORIGIN=(35.,108.,138.75405)
TILT=13.2
F=Frame(ORIGIN,TILT)
def inside(x,y,z=0.):return list(F.pt(x,y,z))
def liftpoints():
    return [(38.63,91.26,up_floor(38.63,91.26)),inside(-8.41,7.21)]
def staff():
    return [
     dict(name='顾舟',role='Vanso · 空间音频工程师',model=3,p=inside(-4.86,-3.46),yaw=51.,decor='studio',scale=1.006,spot='Vanso 28F · 声音工位'),
     dict(name='乔澄',role='Vanso · 科技展策展人',model=78,woman=True,p=inside(6.94,-1.96),yaw=158.,decor='studio',scale=.991,spot='Vanso 28F · 会议室外'),
     dict(name='许岸',role='Vanso · 智能硬件项目经理',model=76,woman=True,p=inside(-1.7,5.87),yaw=-101.,decor='studio',scale=.985,spot='Vanso 28F · 前台')]
def commission(crew):
    from story import voice,use,bank,talk
    def two(title,who,line):
        a=crew[who-5]
        return dict(title=title,who=who,kind='talk',p=a['p'],radius=3.35,reply=voice(who,line),way=a['spot'])
    return [
     dict(title='Vanso · 听见嘉陵江',
       offer=voice(5,'你听，我们做的江景，啷个跟个鱼缸一样？还差点声音。帮我录两段，摆到大厅头，来不来？'),
       yes='我带录音机去一趟',no='江水还有啥子讲究？',
       aside=voice(5,'我小时候住江边，早上一听船叫，就晓得该爬起来了。现在搬到楼上，反而听不到了。'),
       accepted=voice(5,'录音机在我桌子上。先去燕姐那点录锅头的声音，再去录一声船叫。'),
       reminder=voice(5,'别慌到走。把录音机拿起，一段火锅，一段江水。录完回来，我们一起听。'),
       thanks=voice(5,'听到没得？刚才有人在大厅头问，哪点在烫毛肚。我们这个展览，要得！'),
       idle=voice(5,'上班坐电梯，下班走梯坎。录了一个月，我晓得好多级台阶了。'),
       reward='Vanso 大厅声景 · 江与灶',stages=[
         use('取走桌上的录音机',inside(-7.39,-3.394),'录音机就绪。电梯在前台左侧。','Vanso 28F · 声音工位',radius=1.96),
         use('录下沸腾的火锅', [125.74,7.36,.34],'收进了红油翻滚和锅铲碰响的声音。','一楼 · 石拱门里的火锅摊',radius=2.05),
         use('在江边收录一声船笛',bank(98.74,1.5),'船笛响了。带着两段声音回公司。','一楼 · 江边护栏',radius=3.66),
         use('在大厅试听两段采样',inside(1.9,3.59),'Vanso 声景试播中。听听两段声音是怎么接上的。','Vanso 28F · 接待台',radius=2.34),
         two('告诉顾舟试播结果',5,'听嘛，先听到锅头在响，跟到就是船叫。楼下那条街，跑到楼上来了！')]),
     dict(title='Vanso · 窗边的座位',offer=voice(6,'公司要办个展，封面还没定。楼下周岚说她有个好点子，你去听哈嘛。'),
       yes='我去找周岚',no='你们想拍个啥子？',
       aside=voice(6,'我拍了好多夜景。每张都亮堂堂的，周岚一看就说，少了点啥子。'),
       accepted=voice(6,'周岚在四楼等外卖。她天天坐我旁边，一到饭点就往楼下跑。'),
       reminder=voice(6,'先去听周岚摆一哈，再到窗边来拍。你拍的那张，我们就挂在公司头。'),
       thanks=voice(6,'周岚把照片发给她婆婆了。老人家说，原来你在那盏灯底下上班呀。'),
       idle=voice(6,'开会开久了，我就喊大家转个身，看哈江。脑壳一下就清醒了。'),
       reward='Vanso 摄影展 · 封面作者',stages=[
         talk('找 Vanso 同事周岚',3,'你去我那个靠窗的座位，朝江面拍。我婆婆总问我，坐在那点看得到啥子。','四楼 · 风味街栏杆旁'),
         use('从周岚的窗边座位拍江景',inside(1.09,-12.68),'取景完成。照片已放进相册。','Vanso 28F · 临江窗边','photo',3.03,view=inside(1.05,-14.762,1.741),aim=[160.46,-161.319,54.81],fov=74.),
         two('把封面照片交给乔澄',6,'就是这张。窗子底下是我们走过的路，远点就是江。来，你的名字签在这儿。')])]
def staff_chat():
    from story import voice
    return [voice(i,t) for i,t in [
     (6,'来我们公司耍呀？进门坐电梯，二十八楼，走出来就看到江了。'),
     (5,'我们办公室离江有好高？你从一楼走上来就晓得了。'),
     (3,'我是周岚的同事，她让我来排队买冰粉，结果要买十七碗。'),
     (5,'下午那场会改到江边开。我们领导说了，各人带个小板凳。'),
     (6,'在声音工位可以找顾舟，窗子旁边是乔澄。两个都在找人帮忙。'),
     (5,'桌子上那杯是我的。杯盖画了个圈，免得又端错了。'),
     (3,'等一哈到会议室来看展嘛，封面是我们在窗边拍的。'),
     (6,'你从这边看出去嘛，整条江都是亮的。')]]
def add(w,assign):
    group=staff()
    tasks=commission(group)
    lines=staff_chat()
    assign(tasks)
    assign(lines)
    story=camera_job()
    tasks.append(story)
    assign(story)
    w.play['lifts'].extend([
       dict(id=11,title='Vanso · 沧白路入口',p=liftpoints()[0],yaw=-80.),
       dict(id=28,title='Vanso 全球总部 · 访客中心',p=liftpoints()[1],yaw=-44.)])
    w.play['neighbours'][3]['role']='Vanso · 品牌编辑'
    w.play['neighbours'].extend(group)
    w.play['jobs'].extend(tasks)
    w.play['chats'].extend(lines)
def camera_job():
    from story import voice,use
    counter=[119.98,.685,.341]
    waypoint='一楼 · 临崖面坊'
    npc=staff()[-1]
    return dict(title='Vanso · 第一视角',
      offer=voice(3,'小面啷个煮，我们想拍给大家看。帮我送个头戴相机，问哈临崖面坊的师傅愿不愿意戴到起做碗面。'),
      yes='我去问问师傅',no='相机咋个用？',
      aside=voice(3,'镜头朝下，拍锅和手。开关在耳朵旁边，师傅自己按。戴起不舒服就算了。'),
      accepted=voice(3,'相机盒就在前台。师傅姓杨，先摆清楚拍啥子，等他点头再拿出来。'),
      reminder=voice(3,'一楼临崖面坊，挨到百货铺的。师傅忙得很，等他有空再说。'),
      thanks=voice(3,'师傅说他儿子都学会了。过两天我们再去吃碗小面嘛。'),
      idle=voice(3,'上午出去找地方，下午回来剪片子。镜头里面看到的重庆，又有点不一样。'),
      reward='Vanso V01 · 远程驾驶权限',stages=[
        use('在前台领取头戴相机',inside(-.49,3.52),'拿到相机盒了。坐电梯到沧白路，再下到一楼。','Vanso 28F · 前台',radius=1.92,prop='camCase'),
        dict(title='向杨师傅说明来意',p=counter,kind='pitch',radius=2.95,way=waypoint,
            reply=voice(5,'戴到脑壳上煮面嗦？客人些吃个面，不想遭拍进去哟。'),
            yes='人多才热闹，先拍了再剪',no='只对着锅和手，先给你看取景',good=1,
            wrong=voice(5,'先拍了再剪，那不是已经拍进去了嘛。你再想个法子。')),
        dict(title='和杨师傅商量怎么试戴',p=counter,kind='pitch',radius=2.95,way=waypoint,
            reply=voice(5,'对到锅头拍，那还要得。万一忙起来，这个东西碍手碍脚，啷个办嘛？'),
            yes='开关你来管，试一碗，随时能停',no='等收摊了我再过来关',good=0,
            wrong=voice(5,'一戴就要戴到收摊啊？脑壳都要压疼，算了算了。'),
            agreed=voice(5,'好嘛，那就试一碗。相机拿过来，我自己戴。你站旁边，帮我看哈角度。')),
        dict(title='递上相机，帮杨师傅检查角度',p=counter,kind='fitcam',radius=2.86,way=waypoint,
            reply=voice(5,'套稳了。来，按一哈，先挑面，再舀一瓢红油。')),
        dict(title='等杨师傅试拍，再听听他的意见',p=counter,kind='checkcam',radius=2.86,way=waypoint,
            reply=voice(5,'得行，戴起还蛮轻巧的。刚好照得到我这双手。收工的时候我自己取下来。')),
        dict(title='回前台向许岸交差',who=7,p=npc['p'],kind='talk',radius=3.35,way=npc['spot'],
            reply=voice(3,'杨师傅说要得！前台那台机器人归你了。去试一哈，看它爬梯坎比你快不快！'))])
if __name__=='__main__':
    from story import *
    source=json.loads((stage/'hyc/manifest.json').read_bytes())
    w=World('story')
    w.reroutes=source['traffic'];w.play={'lifts':[]}
    old=json.loads((assets/'Speech/Script.json').read_bytes())['voices']
    add_story(w)
    new=json.loads((assets/'Speech/Script.json').read_bytes())['voices']
    assert new[:90]==old[:90]
    print(len(old),len(new),liftpoints())

