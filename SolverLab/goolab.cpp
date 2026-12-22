// Standalone tests for the liquid goo: a splat, a wall, a pulled strand, a ceiling. Prints numbers and writes shaded pictures.
#include "../Source/Underglass/Gel/GooFluid.h"
#include <cstdio>
#include <cmath>
#include <cstdlib>
#include <chrono>
#include <string>
#include <algorithm>
#include <omp.h>
using namespace Gel;
static float R01(){return rand()/(float)RAND_MAX;}static float RR(float a,float b){return a+(b-a)*R01();}
static int fails=0;static void Row(const char*n,float v,float lo,float hi){bool ok=v>=lo&&v<=hi;if(!ok)fails++;printf("%-36s %9.3f  [%8.3f,%8.3f]  %s\n",n,v,lo,hi,ok?"PASS":"FAIL");}
// world: floor z=0, wall x=160 (facing -x), ceiling plate z=330 for |y|<90,x<-60
static GooHit Cast(const V3&A,const V3&B,bool){GooHit h;float best=2;auto T=[&](V3 n,float d){float a=Dot(A,n)-d,b=Dot(B,n)-d;if(a>=-.01f&&b<0&&a-b>1e-6f){float t=a/(a-b);if(t<best){best=t;h.Hit=true;h.P=A+(B-A)*t;h.N=n;h.Body=0;}}};T(V3(0,0,1),0);T(V3(-1,0,0),-160);if(A.x<-60)T(V3(0,0,-1),-330);return h;}
static void Par(int n,const std::function<void(int)>&f){
#pragma omp parallel for schedule(dynamic,16)
	for(int i=0;i<n;i++)f(i);}
static const GooFluid*FF=nullptr;static void Shot(const char*name,const GooSkin&S,V3 eye,V3 at)
{
	const int W=960,H=600;std::vector<float>z(W*H,1e9f);std::vector<unsigned char>px(W*H*3);V3 f=Norm(at-eye),r=Norm(Cross(f,V3(0,0,1))),u=Cross(r,f);const float foc=W*.9f;const V3 L=Norm(V3(-.5f,-.6f,.75f));
	for(int y=0;y<H;y++)for(int x=0;x<W;x++){V3 d=Norm(f*foc+r*(x-W*.5f)+u*(H*.5f-y));float t=1e9;V3 n;if(d.z<0){float q=-eye.z/d.z;if(q<t){t=q;n=V3(0,0,1);}}if(d.x>0){float q=(160-eye.x)/d.x;if(q>0&&q<t){t=q;n=V3(-1,0,0);}}float c=30;if(t<1e8){V3 p=eye+d*t;int k=(int)std::floor(p.x/20)+(int)std::floor(p.y/20)+(int)std::floor(p.z/20);c=(k&1?150:128)*(.45f+.55f*std::max(0.f,Dot(n,L)));}for(int q=0;q<3;q++)px[(y*W+x)*3+q]=(unsigned char)c;}
	auto Pr=[&](V3 p,float&x,float&y){V3 d=p-eye;float w=Dot(d,f);x=W*.5f+Dot(d,r)/w*foc;y=H*.5f-Dot(d,u)/w*foc;return w;};
	for(size_t t=0;t+2<S.I.size();t+=3){int a=S.I[t],b=S.I[t+1],c=S.I[t+2];float x[3],y[3],w[3];w[0]=Pr(S.P[a],x[0],y[0]);w[1]=Pr(S.P[b],x[1],y[1]);w[2]=Pr(S.P[c],x[2],y[2]);if(std::min({w[0],w[1],w[2]})<5)continue;float A=(x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0]);if(fabs(A)<1e-6)continue;
		for(int j=std::max(0,(int)std::min({y[0],y[1],y[2]}));j<=std::min(H-1,(int)std::max({y[0],y[1],y[2]})+1);j++)for(int i=std::max(0,(int)std::min({x[0],x[1],x[2]}));i<=std::min(W-1,(int)std::max({x[0],x[1],x[2]})+1);i++){float e1=((x[1]-i)*(y[2]-j)-(x[2]-i)*(y[1]-j))/A,e2=((x[2]-i)*(y[0]-j)-(x[0]-i)*(y[2]-j))/A,e3=1-e1-e2;if(e1<0||e2<0||e3<0)continue;float ww=e1*w[0]+e2*w[1]+e3*w[2];float&zz=z[j*W+i];if(ww>=zz)continue;zz=ww;V3 n=Norm(S.N[a]*e1+S.N[b]*e2+S.N[c]*e3),p=S.P[a]*e1+S.P[b]*e2+S.P[c]*e3,v=Norm(eye-p);if(Dot(n,v)<0)n=n*-1.f;V3 h=Norm(v+L);float s=std::pow(std::max(0.f,Dot(n,h)),90.f),k=.35f+.65f*std::max(0.f,Dot(n,L)),F=std::pow(1-std::max(0.f,Dot(n,v)),3.f);px[(j*W+i)*3]=(unsigned char)std::min(255.f,50*k+255*s+70*F);px[(j*W+i)*3+1]=(unsigned char)std::min(255.f,190*k+255*s+70*F);px[(j*W+i)*3+2]=(unsigned char)std::min(255.f,40*k+255*s+80*F);}}
	if(FF)for(auto&b:FF->Bonds)for(int q=0;q<=200;q++){V3 p=FF->D[b.A].X+(FF->D[b.B].X-FF->D[b.A].X)*(q/200.f);float x,y,w=Pr(p,x,y);float r=std::max(1.f,b.W*std::min(1.f,1.6f*FF->Gap/b.Len)*.8f/w*foc);for(int j=(int)(y-r);j<=y+r;j++)for(int i=(int)(x-r);i<=x+r;i++)if(i>=0&&j>=0&&i<W&&j<H&&z[j*W+i]>w&&(i-x)*(i-x)+(j-y)*(j-y)<=r*r){px[(j*W+i)*3]=60;px[(j*W+i)*3+1]=190;px[(j*W+i)*3+2]=60;}}
	FILE*o=fopen((std::string("out/goo_")+name+".ppm").c_str(),"wb");fprintf(o,"P6 %d %d 255\n",W,H);fwrite(px.data(),1,px.size(),o);fclose(o);
}
struct Sim{GooFluid F;GooSkin S;float worst=0,sum=0,skin=0,skinw=0;int n=0;Sim(){F.Parallel=Par;F.Cast=Cast;FF=&F;S.Parallel=Par;}
	void Go(float sec){for(int i=0;i<int(sec*60+.5f);i++){auto t=std::chrono::steady_clock::now();for(int k=0;k<2;k++)F.Step(1/120.f);auto m=std::chrono::steady_clock::now();S.Build(F);auto e=std::chrono::steady_clock::now();float a=std::chrono::duration<float,std::milli>(m-t).count(),b=std::chrono::duration<float,std::milli>(e-m).count();worst=std::max(worst,a);sum+=a;skin+=b;skinw=std::max(skinw,b);n++;}}
	int Comp(){std::vector<int>p(F.D.size());for(size_t i=0;i<p.size();i++)p[i]=(int)i;std::function<int(int)>f=[&](int i){while(p[i]!=i)i=p[i]=p[p[i]];return i;};for(size_t i=0;i<p.size();i++)for(size_t j=i+1;j<p.size();j++)if(Len(F.D[i].X-F.D[j].X)<F.Gap*1.5f)p[f((int)i)]=f((int)j);for(auto&b:F.Bonds)p[f(b.A)]=f(b.B);int c=0;for(size_t i=0;i<p.size();i++)c+=f((int)i)==(int)i;return c;}
};
// a body lands: a sheet of goo is thrown out in a crown with thick fingers
static void Crown(GooFluid&F,V3 c,float pow,int count,float rad){const int fingers=9;float ph=RR(0,6.28f),am[9];for(auto&a:am)a=RR(.45f,1.15f);for(int i=0;i<count;i++){float a=RR(0,6.2832f);float fa=(a+ph)/6.2832f*fingers;int k=((int)fa)%fingers;float q=fa-(int)fa;float lobe=std::pow(std::sin(3.1416f*q),2.f)*am[k];float h=R01();V3 o(cosf(a),sinf(a),0);float s=pow*(.22f+.78f*lobe)*(.45f+.55f*h);F.Add(c+o*(rad*(.75f+.3f*h))+V3(0,0,4+h*16),o*s*.8f+V3(0,0,s*(.25f+.65f*h)),RR(2.6f,3.7f),40);}}
int main()
{
	srand(4);const V3 E(-210,-260,190);
	{Sim s;Crown(s.F,V3(0,0,0),560,420,46);const char*nm[]={"a1","a2","a3","a4","a5"};float t[]={.06f,.1f,.14f,.4f,2.3f};for(int i=0;i<5;i++){s.Go(t[i]);Shot(nm[i],s.S,E,V3(0,0,20));}int z=0;float hi=0;for(auto&d:s.F.D){z+=d.Asleep;hi=std::max(hi,d.X.z);}
		Row("splat: settled dots %",100.f*z/s.F.D.size(),85,100);Row("splat: highest dot at rest",hi,0,16);Row("splat: separate pieces",(float)s.Comp(),2,70);Row("splat: step ms mean",s.sum/s.n,0,1.6f);Row("splat: step ms worst",s.worst,0,5);Row("splat: skin ms mean",s.skin/s.n,0,1.2f);Row("splat: skin ms worst",s.skinw,0,4);Row("splat: triangles",s.S.I.size()/3.f,500,40000);}
	{Sim s;for(int i=0;i<260;i++){V3 o(RR(-20,20),RR(-20,20),RR(-20,20));s.F.Add(V3(60,0,150)+o,V3(720,0,120)+o*6.f,RR(2.6f,3.7f),40);}s.Go(.2f);Shot("w1",s.S,E,V3(140,0,110));float z0=0;for(auto&d:s.F.D)z0+=d.X.z;z0/=s.F.D.size();s.Go(1.2f);Shot("w2",s.S,E,V3(140,0,100));s.Go(3);Shot("w3",s.S,E,V3(140,0,90));float z1=0;int on=0;for(auto&d:s.F.D){z1+=d.X.z;on+=d.X.x>140;}z1/=s.F.D.size();Row("wall: stays on wall %",100.f*on/s.F.D.size(),65,100);Row("wall: runs down",z0-z1,12,120);}
	{Sim s;for(int i=0;i<150;i++){float a=i/150.f;s.F.Add(V3(RR(-7,7)*(1.5f-a),RR(-7,7)*(1.5f-a),4+a*34),V3(),RR(2.7f,3.5f),40);}for(int i=0;i<24;i++){int k=s.F.Add(V3(RR(-8,8),RR(-8,8),40+RR(0,5)),V3(),3.4f,40);s.F.D[k].Held=true;}float snap=0;for(int f=0;f<90;f++){for(int q=0;q<2;q++){for(auto&d:s.F.D)if(d.Held){d.V=V3(0,0,170);d.X.z+=170/120.f;}s.F.Step(1/120.f);}s.S.Build(s.F);if(f==14)Shot("s1",s.S,V3(-120,-190,70),V3(0,0,50));if(f==30)Shot("s2",s.S,V3(-120,-220,80),V3(0,0,70));if(f==46)Shot("s3",s.S,V3(-120,-260,90),V3(0,0,90));if(!snap&&s.Comp()>1&&f>3)snap=f/60.f;}Row("strand: holds before it parts, s",snap,.12f,1.2f);}
	{Sim s;for(int i=0;i<200;i++){V3 o(RR(-24,24),RR(-24,24),RR(-8,8));s.F.Add(V3(-130,0,300)+o,V3(0,0,600),RR(2.6f,3.7f),40);}s.Go(.5f);Shot("c1",s.S,V3(-130,-280,180),V3(-130,0,250));s.Go(1.2f);Shot("c2",s.S,V3(-130,-280,180),V3(-130,0,220));int up=0;for(auto&d:s.F.D)up+=d.X.z>200;Row("ceiling: still hanging at 1.7 s %",100.f*up/s.F.D.size(),35,98);}
	printf("%s fails=%d\n",fails?"FAIL":"PASS",fails);return fails;
}
