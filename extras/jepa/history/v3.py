from numpy import*
def play(C,m,Z,G,A,n,p):
 Z(165,t=24)
 x=C()
 r=lambda u:angle(-mean((u-u.mean())**4))/4
 if p<0:
  for i in range(4):
   for _ in 0,1:
    u=C()(30).y(1).p
    v=sorted(split(u,where(diff(u.real)>4)[0]+1),key=len)[0]
    m(v.mean(),125,r(v)+p,18)
   Z(15);G(13);Z(125);m(x(0).c+49*i-73.5,125,0);Z(18);G(18);Z(125)
 elif n>1:
  u=x(54);c=u.c;a=r(u.p)
  m(c,112,a+p,34,0,c,86,a,34,p);Z(-67,1);G(25);A(a);G(34)
 elif x(16).c:
  u=x(16)[:0];a=angle(mean((u.p-u.c)**2))/2
  m(u.c,110,a,12);Z(8);G(5);Z(350);m(x(233).c,350,0,5,-1.57);Z(220);G(12);Z(350)
 else:
  c=x(19).c+1j
  for i in[-1,1]:
   u=x(31).y(i)
   m(u.c,125,r(u.p),12);Z(25);G(5);Z(125);m(c+13*i,125,0);Z(29);G(12);Z(125)
  m(c+67j,95,0,6);m(c+57j,56);m(c,46);Z(99)
