// Standalone tests for the jelly. World = analytic boxes. Writes frames for the viewer and a PASS/FAIL table.
#include "../Source/Underglass/Gel/GelSolver.h"
#include <cstdio>
#include <cmath>
#include <chrono>
#include <string>
#include <fstream>
#include <iterator>
#include <algorithm>
using namespace Gel;
struct Box{V3 c,h;V3 vel;};
struct World{std::vector<Box> b;
	void Fill(Solver&s,float dt){for(int i=0;i<s.NS;i++){Contact&c=s.Contacts[i];c.Valid=false;V3 p=s.X[i];V3 q=p+s.V[i]*dt;float best=1e9;
		for(int k=0;k<(int)b.size();k++){V3 d=p-b[k].c;V3 h=b[k].h;V3 cl(std::clamp(d.x,-h.x,h.x),std::clamp(d.y,-h.y,h.y),std::clamp(d.z,-h.z,h.z));V3 e=d-cl;float l=Len(e);V3 n,pt;
			if(l>1e-4f){n=e*(1/l);pt=b[k].c+cl;}else{float ax=h.x-fabs(d.x),ay=h.y-fabs(d.y),az=h.z-fabs(d.z);l=-std::min(ax,std::min(ay,az));if(-l==ax)n=V3(d.x>0?1.f:-1.f,0,0);else if(-l==ay)n=V3(0,d.y>0?1.f:-1.f,0);else n=V3(0,0,d.z>0?1.f:-1.f);pt=p-n*l;}
			float reach=std::max(14.f,Len(q-p)*1.3f+4);if(l<reach&&l<best){best=l;c.Valid=true;c.P=pt;c.N=n;c.Vel=b[k].vel;c.Body=k;c.Mu=1;c.Stick=1;}}}}};
static int fails=0;static void Row(const char*n,float v,float lo,float hi){bool ok=v>=lo&&v<=hi;if(!ok)fails++;printf("%-34s %9.3f  [%8.3f,%8.3f]  %s\n",n,v,lo,hi,ok?"PASS":"FAIL");}
struct Rec{FILE*f=nullptr;void Open(const char*n,Solver&s){f=fopen((std::string("out/")+n+".bin").c_str(),"wb");int h[2]={s.NK,s.NKT};fwrite(h,4,2,f);fwrite(s.SkinTri.data(),4,s.NKT*3,f);}
	void Add(Solver&s){std::vector<V3>p,n;s.Skin(p,n);fwrite(p.data(),12,p.size(),f);}~Rec(){if(f)fclose(f);}};
int main(){std::ifstream in("../Content/Data/gel.bin",std::ios::binary);std::vector<unsigned char>d((std::istreambuf_iterator<char>(in)),{});Solver s;if(!s.Load(d.data(),d.size())){puts("load failed");return 2;}
	const float dt=1/60.f;World floor;floor.b.push_back({V3(0,0,-50),V3(5000,5000,50),V3()});double ms=0;int nf=0;
	auto run=[&](World&w,float t,Rec*r,auto&&f){int n=(int)(t/dt);for(int i=0;i<n;i++){f(i*dt);w.Fill(s,dt);auto a=std::chrono::high_resolution_clock::now();s.Step(dt);ms+=std::chrono::duration<double,std::milli>(std::chrono::high_resolution_clock::now()-a).count();nf++;if(r&&i%2==0)r->Add(s);}};
	auto height=[&]{float lo=1e9,hi=-1e9;for(int i=0;i<s.NS;i++){lo=std::min(lo,s.X[i].z);hi=std::max(hi,s.X[i].z);}return hi-lo;};auto low=[&]{float lo=1e9;for(int i=0;i<s.NS;i++)lo=std::min(lo,s.X[i].z);return lo;};auto idle=[](float){};
	{Rec r;r.Open("drop",s);s.Reset(V3(0,0,400));float mn=1e9,pen=0,vmin=9;run(floor,3,&r,[&](float){mn=std::min(mn,height());pen=std::min(pen,low());vmin=std::min(vmin,s.VolumeRatio);});
	Row("drop: impact squash h/2R",mn/100,.12f,.55f);Row("drop: rest height/2R",height()/100,.62f,.9f);Row("drop: rest speed",Len(s.Vel),0,6);Row("drop: floor penetration",pen,-1.5f,5);Row("drop: volume floor",vmin,.8f,1.1f);Row("drop: rest volume",s.VolumeRatio,.95f,1.05f);}
	{Rec r;r.Open("roll",s);float top=0;s.P.Stick=.22f;s.P.Wet=1;s.D.Dir=V3(1,0,0);float t800=-1,x0=s.Com.x;run(floor,3,&r,[&](float t){s.ExtraAccel=V3();float v=s.Vel.x;if(s.Touching){s.ExtraAccel.x=std::clamp((810-v)*8,-1000.f,1000.f);}top=std::max(top,v);if(t800<0&&v>600)t800=t;});
	Row("roll: top speed",top,700,900);Row("roll: time to 600",t800,.2f,1.2f);Row("roll: spin ratio wR/v",Len(s.Omega)*46/std::max(1.f,s.Vel.x),.6f,1.4f);Row("roll: body volume",s.VolumeRatio,.93f,1.07f);
	s.D.Dir=V3();float xs=s.Com.x;run(floor,2.5f,&r,[&](float t){s.P.Stick=.22f+.78f*std::clamp(1-std::fabs(s.Vel.x)/250.f,0.f,1.f);s.P.Wet=2.5f;s.ExtraAccel=V3();if(s.Touching)s.ExtraAccel.x=std::clamp(-s.Vel.x*3.f,-420.f,420.f);});s.ExtraAccel=V3();Row("roll: coast distance",s.Com.x-xs,60,900);Row("roll: comes to rest",Len(s.Vel),0,25);}
	{Rec r;r.Open("jump",s);s.Reset(V3(0,0,45));run(floor,1,nullptr,idle);s.ReleaseAnchors();s.Impulse(V3(300,0,700));float hi=0,vx=0;run(floor,1.9f,&r,[&](float t){hi=std::max(hi,s.Com.z);if(t>.4f&&t<.5f)vx=s.Vel.x;});Row("jump: apex height",hi,200,320);Row("jump: keeps sideways speed",vx,240,310);}
	{World w=floor;w.b.push_back({V3(0,0,420),V3(200,200,20),V3()});Rec r;r.Open("hang",s);s.Reset(V3(0,0,345));s.P.Stick=1.7f;s.P.Wet=16;s.Impulse(V3(0,0,260));float mx=0;run(w,4,&r,[&](float t){mx=std::max(mx,s.MaxStretch);if(getenv("DBG")&&t<1.2f&&int(t*60+.5f)%4==0){float en=0,nx=0;for(auto&a:s.Anchors)if(a.On){nx+=a.N.z;}printf("  t%.2f z%.0f vz%.0f anch%d peel%d F%.0f touch%d nz%.1f\n",t,s.Com.z,s.Vel.z,s.Anchored,s.Peeled,s.HangForce,s.Touching,nx);}});
	Row("hang E-grip: still up after 4s",s.Com.z,250,400);Row("hang: droop stretch",mx,1.08f,2.2f);s.P.Stick=.25f;s.P.Wet=0;run(w,2,&r,idle);Row("hang: lets go when weak",s.Com.z,0,120);s.P.Stick=1;s.P.Wet=2.5f;}
	{World w=floor;w.b.push_back({V3(260,0,60),V3(40,35,60),V3()});Rec r;r.Open("wrap",s);s.P.Wet=9;s.Reset(V3(0,0,60));s.Impulse(V3(1100,0,120));int mxw=0;run(w,1.6f,&r,[&](float){int side=0;for(int i=0;i<s.NS;i++)if(s.Anchors[i].On&&fabs(s.Anchors[i].N.y)>.7f)side++;mxw=std::max(mxw,side);});Row("wrap: grips block sides",(float)mxw,4,400);Row("wrap: volume",s.VolumeRatio,.9f,1.1f);s.P.Wet=2.5f;}
	{Rec r;r.Open("puddle",s);s.Reset(V3(0,0,60));run(floor,.7f,&r,idle);float t=0;run(floor,2.5f,&r,[&](float q){t=q;float k=std::min(1.f,q/.6f);s.P.Young=2600*std::pow(.004f,k);s.P.Stick=1-k;s.P.Friction=1-.93f*k;s.P.Wet=2.5f*(1-k);s.P.Jiggle=6.6f+3*k;});float ph=height();Row("puddle: height cm",ph,6,34);Row("puddle: volume",s.VolumeRatio,.9f,1.1f);run(floor,1.6f,&r,[&](float q){float k=1-std::min(1.f,q/.8f);k=k*k*(3-2*k);s.P.Young=2600*std::pow(.004f,k);s.P.Stick=1-k;s.P.Friction=1-.93f*k;s.P.Wet=2.5f*(1-k);s.P.Jiggle=6.6f+3*k;});Row("puddle: reforms h/2R",height()/100,.6f,.92f);s.P.Young=2600;s.P.Jiggle=6.6f;}
	{Rec r;r.Open("frost",s);s.Reset(V3(0,0,300));s.P.Rigid=.985f;s.P.Stick=0;float mn=1e9;run(floor,1.5f,&r,[&](float){mn=std::min(mn,height());});Row("frost: falls straight (drift cm)",std::fabs(s.Com.x)+std::fabs(s.Com.y),0,6);Row("frost: barely deforms",mn/100,.9f,1.01f);s.P.Rigid=0;s.P.Stick=1;}
	{s.Reset(V3(0,0,100));s.Impulse(V3(1500,900,-3500));bool fin=true;run(floor,5,nullptr,[&](float){for(auto&x:s.X)if(!(std::fabs(x.x)<1e6f&&std::fabs(x.z)<1e5f))fin=false;});Row("abuse: finite",fin,1,1);Row("abuse: volume recovers",s.VolumeRatio,.95f,1.05f);Row("abuse: height recovers",height()/100,.6f,.92f);}
	Row("cost: ms per frame",(float)(ms/nf),0,3.0f);{std::vector<V3>p,n;s.Skin(p,n);Field f;auto a=std::chrono::high_resolution_clock::now();for(int i=0;i<10;i++)f.Build(p,n);printf("field build ms %.2f\n",std::chrono::duration<double,std::milli>(std::chrono::high_resolution_clock::now()-a).count()/10);a=std::chrono::high_resolution_clock::now();for(int i=0;i<50;i++)s.Skin(p,n);printf("skin ms %.2f\n",std::chrono::duration<double,std::milli>(std::chrono::high_resolution_clock::now()-a).count()/50);}
	printf("%s (%d failed)\n",fails?"FAIL":"PASS",fails);return fails?1:0;}
