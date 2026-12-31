from numpy import*
def play(C,m,Z,G,A,*_):
 Z(165,t=24);x=C();p=pi/2
 r=lambda u,k=4:angle((3-k)*sum((u-u.mean())**k))/k
 def d(t,z,g,j,h=125,b=0):
  Z(z);G(g);Z(h);m(t,h,0,g,b);Z(220 if b else z+4);G(j);Z(h)
 if t:=x(0).c:
  for i in -3,-1,1,3:
   for h in range(125,44,-20):
    u=C()(30).y(1).p
    v=sorted(split(u,where(diff(u.real)>4)[0]+1),key=len)[0]
    m(v.mean(),h,r(v)-p,18)
   d(t+24.5*i,15,13,18)
 elif c:=x(4).c:
  for i in -1,1:
   u=x(31).y(i);m(u.c,125,r(u.p),12);d(c+13*i,25,5,12)
  m(c+67j,95,0,6);m(c+57j,56);m(c,46);Z(99)
 elif (u:=x(16)[:0]).c:
  m(u.c,110,r(u.p,2),12);d(x(233).c,8,5,12,350,-p)
 else:
  u=x(54);c=u.c;a=r(u.p)
  m(c,112,a+p,34,0,c,86,a,34,p);Z(-67,1);G(25);A(a);G(34)
