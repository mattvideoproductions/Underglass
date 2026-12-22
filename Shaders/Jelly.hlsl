// UNDERGLASS jelly. Traces a refracted ray through the live distance field of the body.
// Inputs: CP camera-relative position, N world normal, Center, FieldMin(xyz,cell), FieldN, SunDir, SunColor, Amb, AmbLow, Sigma(rgb /cm), Scat, Essence, Field, Data, Time, SP(pixel pos), SCol, SDep
struct FGel
{
	Texture3D T; SamplerState S; Texture2D DT; float3 Mn; float3 Cell; float Nn; float3 Sun; float3 SunC; float3 Amb; float3 AmbLow; float3 Sig; float Scat; float3 Cen; float Sz; float Rough;
	float D(float3 p){ float3 g=(p-Mn)/Cell; float3 c=clamp(g,0.0,Nn-1.0); return T.SampleLevel(S,(c+0.5)/Nn,0).r+length((g-c)*Cell); }
	float3 Nrm(float3 p){ float3 e=max(Cell*0.9,0.6); return normalize(float3(D(p+float3(e.x,0,0))-D(p-float3(e.x,0,0)),D(p+float3(0,e.y,0))-D(p-float3(0,e.y,0)),D(p+float3(0,0,e.z))-D(p-float3(0,0,e.z)))/e+1e-5); }
	float Exit(float3 p,float3 d,float tmax){ float t=1.2; float last=0; [loop] for(int i=0;i<28;i++){ float s=D(p+d*t); if(s>-0.12)break; last=t; t+=max(-s*0.92,0.45); if(t>tmax)break; } return min(t,tmax); }
	float SunLen(float3 p){ float t=0.5; [loop] for(int i=0;i<5;i++){ float s=D(p+Sun*t); if(s>-0.3)break; t+=max(-s,1.0); } return t; }
	float3 Trans(float l){ return exp(-Sig*l); }
	float Phase(float c,float g){ float k=1.0+g*g-2.0*g*c; return 0.0796*(1.0-g*g)/(k*sqrt(k)); }
	float3 Fw,Of; bool Held; // held things are real meshes inside the body: find them on screen along the bent ray
	float2 UV(float3 w,out float depth){ float4 c=mul(float4(w,1),ResolvedView.TranslatedWorldToClip); depth=c.w; return c.xy/max(c.w,1e-3)*ResolvedView.ScreenPositionScaleBias.xy+ResolvedView.ScreenPositionScaleBias.wz; }
	float3 Env(float3 d){ float u=d.z*0.5+0.5; float3 e=lerp(AmbLow,Amb,smoothstep(0.1,0.9,u)); return e+SunC*0.02*pow(saturate(dot(d,Sun)),24.0); }
	// what the refracted ray sees behind the jelly
	float3 Behind(float3 w,float3 d,float spread,float2 sp,float3 fwd)
	{
		float vz=dot(d,fwd); float3 env=Env(d); if(vz<0.06) return env;
		float t=40, dep; float2 uv=UV(w+d*t,dep); [unroll] for(int i=0;i<5;i++){ float s=CalcSceneDepth(uv); t=clamp(t+(s-dep)/max(vz,0.25)*0.8,2.0,2500.0); uv=UV(w+d*t,dep); }
		float2 lo=ResolvedView.ViewRectMin.xy*ResolvedView.BufferSizeAndInvSize.zw+0.002, hi=(ResolvedView.ViewRectMin.xy+ResolvedView.ViewSizeAndInvSize.xy)*ResolvedView.BufferSizeAndInvSize.zw-0.002;
		float2 m=min(uv-lo,hi-uv); float inside=saturate(min(m.x,m.y)*18.0); uv=clamp(uv,lo,hi); float self=dot(w,fwd);
		float3 c=0; float wt=0; float a=frac(52.98*frac(dot(sp,float2(0.0671,0.00584))))*6.283; float asp=ResolvedView.ViewSizeAndInvSize.x*ResolvedView.ViewSizeAndInvSize.w;
		[unroll] for(int k=0;k<7;k++){ float r=sqrt((k+0.5)/7.0)*spread; float g=a+k*2.39996; float2 q=clamp(uv+float2(cos(g),sin(g)*asp)*r,lo,hi); float s=CalcSceneDepth(q); float ok=s>self-30.0?1.0:0.02; c+=min(DecodeSceneColorForMaterialNode(q),40000.0)*ok; wt+=ok; }
		return lerp(env,c/max(wt,1e-3),inside*saturate(vz*6.0));
	}
	bool Ball(float3 p,float3 d,float3 c,float r,out float t0,out float t1){ float3 o=p-c; float b=dot(o,d),q=dot(o,o)-r*r,h=b*b-q; t0=t1=1e9; if(h<0)return false; h=sqrt(h); t0=-b-h; t1=-b+h; return t1>0; }
	float3 Eye(float3 p,float3 c,float r,float3 look,float lid,float3 V)
	{
		float3 n=(p-c)/r; float3 up=normalize(float3(0,0,1)-look*look.z*0.999+1e-4); float ca=dot(n,look); float ang=acos(clamp(ca,-1,1));
		// a clear cornea sits over a sunken iris: looking from the side, the iris slides under it the way a real one does
		float3 nr=normalize(n+(V-n*dot(V,n))*0.20*smoothstep(0.95,0.35,ang)); float ai=acos(clamp(dot(nr,look),-1,1)); float az=atan2(dot(nr,up),dot(nr,cross(up,look)));
		float pup=1-smoothstep(0.455,0.50,ai+0.008*sin(az*7.0));
		float3 white=float3(0.70,0.675,0.62)*(0.72+0.28*smoothstep(1.9,0.5,ang)); float vein=1-0.10*smoothstep(0.95,1.7,ang)*(0.5+0.5*sin(az*9.0+sin(ang*7.0)*1.6)); white=lerp(white,white*float3(1.0,0.86,0.80),smoothstep(1.0,1.9,ang)*0.6); float3 alb=lerp(white*vein,float3(0.006,0.007,0.008),pup); float iris=(1-smoothstep(0.70,0.745,ai))*(1-pup); float fib=0.62+0.38*sin(az*46.0+sin(az*11.0)*2.2+ai*6.0)*sin(az*17.0+1.3); float3 ic=lerp(float3(0.20,0.105,0.022),float3(0.040,0.105,0.028),smoothstep(0.49,0.66,ai))*(0.75+0.9*fib); ic*=1-0.80*smoothstep(0.62,0.72,ai); ic*=0.75+0.9*saturate(dot(nr,-Sun)*0.5+0.5); alb=lerp(alb,ic,iris);
		// lids are the jelly itself closing over the eye
		float hgt=dot(n,up); float open=lerp(1.02,-0.15,lid), openL=lerp(-1.02,-0.12,lid); float l=max(smoothstep(open-0.05,open+0.05,hgt),1-smoothstep(openL-0.05,openL+0.05,hgt)); float3 skin=exp(-Sig*Sz*70.0); alb=lerp(alb,skin*0.36,l); // the lid is the same gel, so it takes the colour of whatever the jelly has become
		
		float ndl=saturate(dot(n,Sun)*0.85+0.15); float sl=SunLen(c+n*(r+0.6)); float3 li=SunC*ndl*0.318*Trans(sl*0.8)+lerp(AmbLow,Amb,n.z*0.5+0.5)*1.05; float ao=saturate(0.55+0.45*dot(n,-V));
		float3 h=normalize(Sun-V); float sp=pow(saturate(dot(n,h)),900.0)*14.0; float3 rf=reflect(V,n); float fr=0.03+0.4*pow(1-saturate(dot(n,-V)),5.0);
		float wet=smoothstep(0.10,0.0,abs(hgt-open+0.03))+smoothstep(0.10,0.0,abs(hgt-openL-0.03)); fr+=0.05*(1-smoothstep(0.70,0.80,ang))+0.10*saturate(wet)*(1-l); // the cornea stands proud and shines; tears gather along the lids
		float3 sock=lerp(1.0,0.62,smoothstep(1.15,1.75,ang)); return alb*sock*li*ao+(1-l)*(SunC*sp*0.25*Trans(sl*0.5)+Env(rf)*fr);
	}
	bool Holds(float3 p,float3 d,float tmax,float jit,out float th,out float3 col)
	{
		th=1e9; col=0; [loop] for(int h=0;h<3;h++){ float4 B=DT.Load(int3(53+h,0,0)); float a,b; if(B.w<0.5||!Ball(p,d,B.xyz,B.w,a,b)) continue; a=max(a,0.0); b=min(b,tmax); if(b<=a||a>th) continue;
			float st=(b-a)/12.0, lt=a; [loop] for(int i=0;i<13;i++){ float t=a+st*(i+jit*0.9); if(t>b) break; float dep; float2 uv=UV(p+d*t+Of,dep); float s=CalcSceneDepth(uv); float lo=dot(B.xyz+Of,Fw)-B.w*1.1; if(dep>s&&s>lo&&dep-s<B.w*2.2){ float x=lt,y=t; [unroll] for(int k=0;k<4;k++){ float m=(x+y)*0.5; uv=UV(p+d*m+Of,dep); s=CalcSceneDepth(uv); if(dep>s&&s>lo) y=m; else x=m; } uv=UV(p+d*y+Of,dep); if(y<th){ th=y; col=min(DecodeSceneColorForMaterialNode(uv),40000.0); } break; } lt=t; } }
		return th<1e8;
	}
	// the light really falling on the body: the scene around it on screen, above and below
	void Around(float3 cw,float3 rt,float3 up)
	{
		float2 lo=ResolvedView.ViewRectMin.xy*ResolvedView.BufferSizeAndInvSize.zw+0.002, hi=(ResolvedView.ViewRectMin.xy+ResolvedView.ViewSizeAndInvSize.xy)*ResolvedView.BufferSizeAndInvSize.zw-0.002; float3 hiC=0,loC=0;
		[unroll] for(int i=0;i<16;i++){ float a=(i+0.5)*0.3927; float rr=(i%2?95.0:190.0)*Sz; float dep; float2 uv=clamp(UV(cw+(rt*cos(a)+up*sin(a))*rr,dep),lo,hi); float3 c=DecodeSceneColorForMaterialNode(uv); c=c/(1.0+dot(c,0.05)); float w=saturate(sin(a)*0.7+0.5); hiC+=c*w; loC+=c*(1-w); }
		Amb=lerp(Amb*0.35,hiC/8.0*2.3,0.8); AmbLow=lerp(AmbLow*0.35,loC/8.0*2.3,0.8);
	}
	float4 Go(float3 CP,float3 N,float2 sp,float time,float3 ess)
	{
		float3 cam=DFHackToFloat(PrimaryView.WorldCameraOrigin); float3 V=normalize(CP); float3 fwd=ResolvedView.ViewForward; float3 off=Cen-cam; float3 p=CP-off; Fw=fwd; Of=off; Held=DT.Load(int3(53,0,0)).w>0.5; Around(off,ResolvedView.ViewRight,ResolvedView.ViewUp);
		float3 Nn_=dot(N,V)>-0.02?normalize(N-V*(dot(N,V)+0.02)):N; float eta=1.0/1.36; float3 d=refract(V,Nn_,eta); if(dot(d,d)<0.1)d=V;
		float jit=frac(52.9829189*frac(dot(sp+5.588238*fmod(ResolvedView.StateFrameIndex,32),float2(0.06711056,0.00583715))));
		float3 T_=1, L=0; float total=0; float Ice=1; float3 pos=p-Nn_*0.35;
		[loop] for(int seg=0;seg<3;seg++)
		{
			float t=Exit(pos,d,240.0*Sz); float hit=0; int eye=-1;
			[unroll] for(int e=0;e<2;e++){ float4 E=DT.Load(int3(48+e*2,0,0)); float a,b; if(Ball(pos,d,E.xyz,E.w,a,b)){ a=max(a,0.0); if(a<t+1.5){ t=a; eye=e; } } }
			bool thing=false; float3 hc=0; if(Held&&seg<2){ float ht; if(Holds(pos,d,t,jit,ht,hc)&&ht<t){ t=ht; eye=-1; thing=true; } }
			// light gathered along the way
			const int M=seg==0?7:3; float dt=t/M; [loop] for(int k=0;k<M;k++){ float3 q=pos+d*(k+jit)*dt; float dep=max(-D(q),0.0); float s=SunLen(q); float cl=0.72+0.5*sin(q.x*0.11+1.7*sin(q.y*0.07))*sin(q.z*0.10+q.y*0.05);
				float3 sunl=SunC*Trans(s)*(Phase(dot(d,Sun),0.62)*0.75+0.0796*0.55); float3 amb=lerp(AmbLow,Amb,saturate(0.5+q.z/(90.0*Sz)))*exp(-Sig*dep*1.6)*0.26; L+=T_*Trans((k+jit)*dt)*(sunl+amb)*Scat*cl*dt;
				// frozen: a frosted skin over a milky blue heart, with sparks where a crystal faces the sun
				if(ess.y>0.001&&seg==0){ float sh=exp(-dep/(5.5*Sz)); float3 w=q/Sz; float fl=0.65+0.35*sin(w.x*0.31+2.0*sin(w.y*0.23))*sin(w.z*0.29+1.7*sin(w.x*0.19)); float sc=ess.y*(0.042*sh*fl+0.0075)/Sz; float3 li=(SunC*Trans(s)*0.040*exp(-s/(26.0*Sz))*(0.55+0.45*fl)+lerp(AmbLow,Amb,saturate(0.6+q.z/(80.0*Sz)))*0.62)*lerp(float3(0.34,0.68,1.0),float3(0.80,0.93,1.0),sh); float3 ce=floor(w/2.6); float rn=frac(sin(dot(ce,float3(12.9898,78.233,37.719)))*43758.5453); float gl=step(0.985,rn)*pow(0.5+0.5*sin(time*2.1+rn*900.0+dot(d,float3(31.0,27.0,23.0))),14.0)*sh; float a=1-exp(-sc*dt); L+=T_*Ice*(li*a+SunC*0.10*gl*ess.y); Ice*=1-a; }
				// glow: light made deep inside, in slow drifting strands; the skin stays clear so it reads as a lamp in gel, not paint
				if(ess.z>0.001){ float3 w=q/Sz; float core=pow(saturate(dep/(44.0*Sz)),1.7); float st=0.5+0.5*sin(w.x*0.15+time*0.9+2.0*sin(w.z*0.10-time*0.6))*sin(w.y*0.13+w.z*0.06-time*0.7); float hot=core*(0.35+1.3*st*st); L+=T_*Trans((k+jit)*dt)*lerp(float3(0.02,0.85,0.42),float3(0.45,1.0,0.72),saturate(hot))*hot*ess.z*0.030*(0.9+0.1*sin(time*1.7))*max(dot(Amb,0.333),0.22)*(dt/Sz); } }
			if(seg==0){ [loop] for(int i=0;i<48;i++){ float4 B=DT.Load(int3(i,0,0)); float a,b; if(B.w>0.01&&Ball(pos,d,B.xyz,B.w,a,b)&&a>0&&a<t){ float3 n=normalize(pos+d*a-B.xyz); float c=saturate(-dot(n,d)); float rim=pow(1-c,2.2); float3 h=normalize(Sun-d); float gl=pow(saturate(dot(n,h)),120.0)+0.55*pow(saturate(dot(-n,h)),40.0); float3 tr=T_*Trans(a); L+=tr*(Env(reflect(d,n))*rim*0.75+SunC*Trans(SunLen(B.xyz))*gl*0.35); T_*=1-rim*0.72; } } }
			T_*=Ice; Ice=1; T_*=Trans(t+(seg==0?13.0*Sz*exp(-t/(9.0*Sz)):0.0)); total+=t; pos+=d*t;
			if(eye>=0){ float4 E=DT.Load(int3(48+eye*2,0,0)),K=DT.Load(int3(49+eye*2,0,0)); L+=T_*Eye(pos,E.xyz,E.w,K.xyz,K.w,d); T_=0; break; }
			if(thing){ L+=T_*hc*1.25; T_=0; break; }
			float3 n=Nrm(pos); if(dot(n,d)<0.0)n=normalize(n-d*(dot(n,d)-0.02)); float3 o=refract(d,-n,1.36); float c=saturate(dot(n,d));
			// where the skin is pressed against something there is no air gap: no mirror, just the thing itself, lit by what comes down through the gel
			{ float dep; float2 uv=UV(pos+off,dep); float4 Fl=DT.Load(int3(56,0,0)); float touch=dot(Fl.xyz,Fl.xyz)>0.5?(1-smoothstep(2.5*Sz,8.0*Sz,dot(pos,Fl.xyz)-Fl.w))*smoothstep(-0.15,-0.6,dot(n,Fl.xyz)):0;
				if(touch>0.01){ float2 lo=ResolvedView.ViewRectMin.xy*ResolvedView.BufferSizeAndInvSize.zw+0.002, hi=(ResolvedView.ViewRectMin.xy+ResolvedView.ViewSizeAndInvSize.xy)*ResolvedView.BufferSizeAndInvSize.zw-0.002; float2 q=clamp(uv,lo,hi); float3 g=lerp(min(DecodeSceneColorForMaterialNode(q),40000.0),Amb*0.12,saturate(length(uv-q)*14.0)); float3 through=(Amb*0.30*Trans(34.0*Sz)+SunC*0.10*Trans(SunLen(pos-n*2.0)))*0.22; float3 tex=g/max(dot(g,0.3333),1e-3); L+=T_*touch*(g*1.1+through*0.22*lerp(1,tex,0.85)); T_*=1-touch; if(max(T_.x,max(T_.y,T_.z))<0.03)break; } }
			if(dot(o,o)>0.1){ float F=0.024+0.976*pow(1-sqrt(saturate(1-1.85*(1-c*c))),5.0); float sprd=Rough+0.00006*total; L+=T_*(1-F)*Behind(pos+off,o,sprd,sp,fwd); T_*=F; if(max(T_.x,max(T_.y,T_.z))<0.03)break; }
			d=reflect(d,n); pos-=n*0.8;
		}
		L+=T_*Env(d)*0.6; return float4(max(L,0),total);
	}
};
FGel g; g.T=Field; g.S=FieldSampler; g.DT=Data; g.Mn=FieldMin.xyz; g.Cell=max(FieldCell.xyz,0.01); g.Nn=FieldN; g.Sun=SunDir.xyz; g.SunC=SunColor.xyz; g.Amb=Amb.xyz; g.AmbLow=AmbLow.xyz; g.Cen=Center.xyz; g.Sz=max(Center.w,0.1);
float3 sg=Sigma.xyz; sg=lerp(sg,float3(0.0022,0.0085,0.050),Essence.x); sg=lerp(sg,float3(0.0150,0.0050,0.0020),Essence.y); g.Sig=sg/g.Sz; g.Scat=Scat*(1+Essence.x*0.5+Essence.y*1.6)/g.Sz; g.Rough=0.0012+0.006*Essence.y;
float4 r=g.Go(CP,normalize(N),SP,Time,Essence.xyz); float unused=(SCol.x+SDep)*0.0;
return r.xyz+unused;
