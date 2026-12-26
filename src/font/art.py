"""Original Chess.ttf artwork. Standalone vector data.

All dimensions use the font's Cartesian axes (y up). Coordinates specified
by the caller may be fractional. A fontTools TransformPen can position each
tile on the board. This module has no third-party dependencies.
"""
import base64
import json
import math
import zlib

# The table holds compact, precompiled quadratic outlines.
_OUTLINES, _WIDTHS = json.loads(zlib.decompress(base64.b85decode(
    b'c-rl~hn6kLavk<90x91Or8jh<yrD#qkk=z95(Fp%3g%HHMS;+_D|ck<h&<iL^zEL$bLXMgnpr2hZdF!Rn#eFaB7XH}zx9v)_'
    b'}72*2fzNOzx7vs^{ZdaQJ(OB_}wR=M;Mz<^Mc0zpmFVjmS@)=zbe5RO0iwi`oOFw$>!ICo77g;e|j0u>dgna{<DUil&8=FUa'
    b'U=^*@M)(<#U|0me+HeUd{a0@BhPJ|KV@T2!*E@(*Bm_q!7)?pky3M;<3oDT0_%$d5)y-OM0vP8^1sKJ8F6HzIxCldD|(m?W{'
    b'AI*(3Qkj!d{{??vOdVt>qFt&d)`^)dDb%kQRovDRZAM~gMQY`%u$kL)8eQe*phF9`YFRBGP-IER0Zm+jAS{2@Kv?e{*k{XTc'
    b'A^1G=%to@Xa;ZEh{T;q!Wk&CyVIkUa&5tQFeWuMtJjuB7u<=o<m|1o@a+u-ary+wXEHGFn+K88G(m(!ceF}*qa{I<;bZTgAw'
    b'yQ%E+oBJ{3dA^+AJdgR!-RHLs&TrKzlHW~@cC7qk$V+}Xza@`z@%#MN%=xXl#N>BV+2^<PW5~;RIlpBb^IN*lZ<(Cmsyjq}c'
    b'Qe!Hx2ALJ=2v?+pMNBu-%>cgMfbP-ZmRhF)_x3m9WUp%j$?jn_xa6}^IJkw&dT}C)91IvW5`>6IlnC*^V<&2mJ8=M*F6*RtI'
    b'N>mx3y!)TYovftsnD?d-qd49s}9a%USE`m^IwXUZu%Zk)!q{a#f`1t76?*IlrmxA(Y=uRiEG9jv?>;<^1-3{?RzUBOU`e(#u'
    b'&J>6o<<k6s0?iWGT}a#f^|j{e8W`Hf8nqj7#?_4yt381m6y&hO~Q{Eq7L8w2MzMx7!%<YH*Y>2gfYj4$VR#&I4moZopKa<jd'
    b'h-`S4&owXcXg-lmDt!;Uq+ZZknxmaEudGX?}knG9h6z4qX;?S{QGQ$65GJ+loosGqHT;!*?-`dt6{Pu|TR`g%Ox~=kGLXbb='
    b'`Nv*@7|9SW|A_ua)PIrB(SIrU7nN(IC+L#=%j)C9L+;hNIrfL;MeSzB`d6J8tbBdz`uE0n3K^Z0IcgY+lZ+&@?yA+2UR~|)_'
    b'v4*=ETtc>&h5DRJXF}kZ!GPgDW?ph@jJ+DK#%Wrmdo4n(F=VCeyyiqye7-aH_YSP$mG{AzZw7T-!R)+RBf+`S*FqW#otEDb>'
    b'YjHHXZ-!BraDY<?8p4N5+`8k;WK{u6xC;xlcKp{F$<@#IbY()hY0czlC1^j{Ek)%uhqtFxo@A+zfah<=1K}J?6IPxp(8btIw'
    b'#{*UF!|v-4cE4$=C>-<!@N-^z+z&qe(jX)iZh$#@^R&1$Jt<*m`SPK?R+PK=nFuGd$On!auQ;_pqbe~;C66`l`9N4>uOJ@A|'
    b'7x;s_X$YM4QG}n`4Ky%%l>VESKYZj`G@cPByo9<7zk8Ek`n>U^H`ck`M{gOMs<j$W!?z}Bcf?ZASMbPP_bzchIxeKt9mG9k>'
    b'MWIP|y9@1rj%q{b#vg^Z_8VgGX1(N4xbq;DSMm8<!u9$`<L^z#s1_2vI!N-!Nh*2am&Z(6ECX~@>xo?t?c$(Jp*bB-T3L~`z'
    b'lGg#aTE`I^EeDko9@cILF;iHj$=G@p`#jZ&LjG@V1Jx)=#7$V2Xb(7KSl(Ua%3Tg4SVq^(u4B4%5YmHk!3adK{sD+<G81j4b'
    b'J1p#T`yJUtptOF3%fE&uEu|&}c3Q4c+4S_0fzy_-xlp5h+#|kz#j|I<D2;=Uu%=1l=V*^z4Fn@0Id!7tvDxU~4ipr9M@YOuL'
    b'GY^NCVzUDFxgrJ>;+@-hmK(v2-=)~yEYKOic{d`CBokl9rjSXawF^SVgRpw{Lq)%1fu`a@9<z}9DNc1WD`P&SXl?}FC7BljG'
    b'1FFeA)cJ?^7_1jgb>0oAEKW?#wUQ|$8EUS&|G{t1lI>IC5b(pyTQT0g2f-6n0ucN(aA6my=QW0o9o0Gn`tO1#7B*rk2UV<2C'
    b'dDrS^(uFi2#0(YgFbDcw1HVlLV@z(<{$sGKt}e_b>EoWb#+c7WtQ>7K;`{Vn5xkO%d5LQ58&qxfId%V*ytF8OV_xs!x94L_z'
    b'$rLZ5Pvv^X+6uajf-=0%!Q_H5wy+`gjvpATK(jl=Gtto3q)4^F03)G4bWUO5Q#46dE8@WUTBPI=;i_!RYecINYw8@>les9rI'
    b'@w}I;h%aGz{u`4^|?d6<XVrd-PrM>>!`cYikuMo=Y47E#JQc`_d1ZOdj`C(o^WYMyu1q?`ca+=d(g<n{to7OP(D(jcZOzGN7'
    b'E5L=loLpSCI_bSOrb>Gue&&w{Qzut4jI#j{ms9Bmq%k9#toRR;67z8K6GgZTw8n2MID$1J+4776vl>9x4a@C}gnm(}(4RV8}'
    b'aBzj#okKPZBi0zcMa!;D?E%?f?zql+$(*t{&*QV7rmnMt*Hx2XRW<dpdx!NLf+ao7my!wpQDAxn-Q482wxjk`~iuD0Dht}Qx'
    b'z?l(R#Sq+I={{YXy>^|Yp6$E9C~ML7*NUhr6XvC1*RW-goEBS~dL27#CcO^UI@ESk4|>==7$-j4*9v2s*r|M1FWLIgYqY*WS'
    b'Y@AK(&M+l>cMXmTEAUr9TVKovFd9Fa11-Fi#oP#`k1#`Z7v#wPMxEQ)v9w>o6j#eT+`iF*O6h@ZGCR-vYLLJ>vVdJROW~-Hl'
    b'J0%7rN=_uCK{e?{AAvdc9=Z=WRr%tKZYIKMTc|Z3?aLYHJjBALQU(bCHxgrKKuG<BHAbKBwM8&-NBee`?M9GyFKOtwd?@#N1'
    b'U>>1mA-Rk*q6`XO%(cwkX0V;^DBwAZbjl;<0~&9ALaX|2v&yICkVEpM9;Q;4NlZ)-dyw^$SO#4M@^j!=d3KlVvqLoB4Vg9hz'
    b'&5$KL;>i;lr(*aueeAm@$Q*s1bi#$C06WIMe#MY<lJt@Fymh=$IHdJW|8bzHeF!`1;AAl;rXot~3J}IjDIg**A*TGuUXfwoO'
    b'r^3TJs0$6lcU}0e!5=t?J1u_`jujOuCfqIIj*$`O{#^Ma>_U3vuO8-_A3;6RgbzY@(t2blzf1$y&6Kc4tVVh#)`_B4<*~SKj'
    b'q{-u|27sRW98NAbjf#cED>CsG8Rr$wL?do!1l4DL0Hz_;_Ojfe6-@jcGp(?xjxjfxKvN<U$Zl6)G6oKV_WKLTX2N!O3yu*YI'
    b'3IZiFs&u&^wS@>F2`T!i<GxFL$5UtgG}n7FVo8dD9v-p6B=N<F9>b5$A27iD`YI${O(4)x*U18W9u=PVnljOqFfd2((cTZ&`'
    b'~pfYn8-Ca}J|y}{-#_fZ=Vx|xru_522#`fIEayg!ZFgUEaCRWhku=zLs{cdYc-TbZU<$O2JEadj#ij_x*E3OdGAuW?S$4^@W'
    b'2Zk+Ls{XQ;Pj7EaEz8a@5+078Y_VyR?U+yEnCXSaB-iD@|I0qtM(8cAo9aU`Pdw><L+2bSJW`)kXb><zL@3pNu!sj2<;kKkQ'
    b'od+TJl7>7wr|rT_Zvr+UHCu7QggYq0iILWoGqJywBf^IfYkYtx6fenW=IMyKPo<?vOlb8k3mqRp386Ua$3SnMdTuQd+1w!4t'
    b'h(2%uz0q0C$%3<8ToxUA6VtgDxk0J209u|wXTTcD5{D#jj>hWTve1<9Fs2atFFuBH>7nIDR~_p1*v8pklAv_1Cc}U8|)R=-D'
    b'`O%$h^1NW7l1MP%Er4d+fT~v6SMCH6N0zF3_30F?;N~JGKscar4i-4l#f#WD{VIU59M6QM@sG>^c;*=j4sqW7lD+kk+g*d+a'
    b'(y7N#)X;LGSbSQn<Xq3#YyhcK~FL8i>wLsbBS(ge5)t){Z2K+KRI0#|ZJht!O-l#EHEhAf))&>7s|-dAA;2i{b}40gtD_dY1'
    b'32%I}OU52e{fBrM!Vk34_)W+iKS%ppLHg-K!qk9FqoL)Wn59w%5PeqMyn~ulzcwA2pAr57+)~PdG61<3;YZe^hW-I?xpxa%D'
    b'M5$@R&NeF%K$;rTioD45{{m}CGR%q%Vmk+P4SJ)6cWL(K8N7|5C{z4*H1=iwaUU5`OZKNKphWtVqWV5!A9=sc;@hkTpNKj9i'
    b'3}6pSIPgln*Ls8`=i?OEzI6yYt&Dn{r-H~>CdNQ{`{Kad-b}{z~z2aNBtH}@vhAL<kGbqi}z&PCzpcd-g~m`lS{!n#_W!4`{'
    b'Yuv+<Q;9eR3&SzU`iD`{Yuvh@<yp+b5TT<=%U;?UPHvKQb=v<50GZV1BGj9U!|caZ-ExepvdCX_%*a@{=RxpIj08JT2pd<iE'
    b'x3a2t~UOV?MfgX`aD&ir&V<#l8HN1@&BJ-HRA@K(>uV^ih5z=m7l7H{*tJa&|PG~nQ;(I20_QE&Z1(cX7Ce<T>=ZLXCMYx^G'
    b'vRC$|2?J#;>ivxOc1KIm<$A59`315)uZ-z|&>5izxcB2NVTaS9&P@xU5^buTB=k+8KsSXAt(n7He+FdnSf}02ky*`T_Wh42q'
    b'HVS3JMH6+mHr7yIOkRUBh~8Uk%&tQk)BA-cUJSHK+pq`?jom86bui%3hPsrX%#21nT9KoK*QaWTMU;hRSh=Z^b``}yuR~nY`'
    b'$4lEp|$<GW{K~u-TQ-I_7l1Y`!6)HSD^KKp~i3=fWhMUbR3bqzV7AyLYHX!m*d}8UpOydtDLX4`p$XmILrw+o<8q5__-d0`2'
    b'>#y<@I^2t9h(9p>?t2enYjcb{bKn<+u)Ujt5f=4mWPJvuvDQR&l@A@Ee3)EeCpa+BZTB=eOr|KgR^NKaN%Gjz+~^=GbD7+x2'
    b'5EoG1LCko8s!O9`tXEs%MwV}q=NrbLB%YS8g2Lhp4G4tm%<ZOw&2)<F}pj(Y}?+ClrE?DX$`vC}Vh`o&Ja*y$s78rRIL^#DD'
    b'BMQ8Ue322@@Dym5ca9rte+=Ch5v#>U>O=wt6@4+grx)K|}`ea^fbn0Z>PF{3Yrk3Pc0=}Et9k7#HA`l!NIo)BR)vKLnY;B+I'
    b'ch#@j>RZdxfCf#idKDw8VlP1CO)X-Gy0LozBF}r(L-cP&cRXx4s`XY_Z&VkALue!qW*CXV4AZZ}Vx#xN@x^w^@OKrAgSu*9n'
    b'5NqTc5e2wtoEAj__F@JsqGOqDt<2xA&vuVl^h?$Q*qp2U*mY@p2RJ(SK?|%ZFqpjSFTnBE$E!W^;6ZRg>V+55u9K)oS^Gro2'
    b'`So^7JSqja9}ljdgd{mV|Bu-&b?e<uzlOJzeYGK=y0zIN(0mJxyGy8di|9wJEf|3-|0kydQA?r<zLcnrpZ{Wkn?*z=I0wOV{'
    b'vgH!9FYbR)qcUeZbH*^NMkNbA`84%5`$3y_ZngohqjP6y#n1Bzd~pb(`o*B72XhZ}%*ShwoIe`**H-MycUZpW!x)z%Lebj^<'
    b')!B-uc63mp%DPHfUpm?jpdOgt&hjp6|-Nd);bpU*h!ek*)XyN`7@}BOFHIt(zw^P^q!3wb_1yFB0)gVj(@)fT`w&C^W*Dr$@'
    b'5Fs~{9qQ&AzUx>1?3`Nf^_brbWPmHC`yv^{m#l+$m=6yA_Lj2w+goCuonXf(u%#`Hx8x^zw+H)5I0QsliZtu(Lp2`wk-3B-9'
    b'7(#g;8PxDyc4T@D>P#9%xMzP(g8FKP&`$0{8&)uDdNj80lO6n;Z4Mm#|VTksPvBumA)Da6WsAMAuH;evWk=U<8I)&rt2A&5P'
    b'JOKlA5XhED-H4DD@YV`g=gBCk$1@oG87w4vaF&VU~E-h(Lil)gI@#dMmg9-~=`0R5+{i!x$YX0_N0KIx2RQK!enVfgV!Z?|2'
    b'NFSUcHFXTkcFTXrx7`cA7P`d;H3zz~32t700Hfhpj|p5+bLq*`sfI!tl;e6Rk!vV1go2O_~wc=zilH`oOum##r1AW0fZ<u<&'
    b'xO)$J}!RE6vH%Qae8V@2&)<MVTbLjSb4(WIvSDT^-<{I>-e%#p(sO%k}@n>S;XM@X;*sLlZ$KAJNc0(X7m?#2$?x*5#Gobr*'
    b'a9?%zXdR+>ZmX)g)!zrr&km<p*Ge=@8ywv!nixPAz0f&5jAOqR<A*c_3Wk8wpN63|YAHYV`QrfYYPAL?OuxTmB!Y{NJ?1!^^'
    b'>l`PXfpc@@HsO*c3sQ!(Gn$0wYk;m?aJvq)ecs0-6keOu~C0NP&qvsCS|D0dc@+X<6|~7%%)X8EXDLU*lGtS*xJAEwwLr2A@'
    b'Gl||A^+$w@r`iHQB%=H*f=G8bTjv=<FF>ze7ghAJ0_u<HRLAwhg`89P|U5Yi`E}Tr<YK*TC~WOUXyD|388);#;GfKcaJgVc$'
    b'O&`~I_G%)cjM`$tt~{-P-zAJrZ{D*d}I@g3tD-lW%D7rx(vQ~s#1{!yv>GlH$&pe%gBvu`VqKdK^h-OhEZiozKn^AT6q?ZBC'
    b'D2W4M`n><v<UaEWR+0N};PpJ1#pt60Fn)Y<4c-t8K$TfDaoW>V;``f_VzZT^ch(WsTvY^_WrlM5v$p_7QY9ALg?`geV(7XpI'
    b'wUch07^5b*6I&5PwXM~Z45x7-$C9JP)^awqSUJ#Q^+1ck^h&fC(x?(GhJ=+wh@m~wKwuFq*8N#*c|(hJM~flzKKqc4zQO8fX'
    b't8x{7!8$?$jmtG+c6id`@wL4W}#LRGz$zJk1)^#&Eg({X4?Uptp{kfWe3dyzedn3Xo6;O4?(l_GSBl;1gpnNwweq#)HFS<(5'
    b'YDrWzztAc~+w?fbBAR_&t!u_^i;{rre|Nl4q;M=dAu`W%yXJS>0fGbJjRIp_^j!a8I2kyJnTboA9k^E0*`*&3sm9ZBy>icge'
    b'H!*jT^wwXuHajnxDe7foL@8rd0Ck`TBY;dL1jS~s|&(d&TYJy6>m0@)6@9JV4uKtVTx`H+fSgE%`<k&^~kkRiOa*|UIxp0ri'
    b'H0-beBBM44`hRBxNgMu|7$q|%^HKboGYl}1l_(0HPv1b9AWScenyM!*x6779M684j}^*#Jq$>>Z#q+}6Rb+8^;pNscX_KeZN'
    b'?#Zdzvru^0CKMjNOK9c<4*jTKi*wQ7foU9&zylr#Frr!aFs7Nn%=PX|TGeA%>IemnQ}PAxcl(;{$@d&Wvw07)T=Uueu5kbp_'
    b'ksPs?7Z)V5GFH_Np|S+*gAX7>jIlLEvgVvYU+3FvZ-`~D??%_X1tNiD%v{UQf7JxIK+LmH;Wm$u&LaxwEEgEzxZ3>YRSkmeO'
    b'DHPf=<gSxM8MEb6ro>Ld&CuOu`Zy!(9n-?Vm!!)Dq51Zf}5dUhz!iYGKM4C5Ovi^&P-p(B?twysTxGn|b(AE8u|jxA3^?*XO'
    b'4!zGlP6F|V@%C^ECBOxVHAA}_FP)s}KKd-px-I#6&;cL%_e6jyLsw%Xrd7r&B8wZSwv4_epII>}nK)B^z7PZ~(80Qw(Ux8*+'
    b'NT|!@gr>+|v<vz6~2tDUR!x!!wx!N=1gdpGa+Fr?ni?b<qr$fDmzG_EU_(ibvRXpRmV=%)N=nx;kT@f}E{C@g@nnP$`6coSW'
    b'ctNoYbzwp9$%zI790v9Kfm>fYW7fjW>}B=Hmne}tw4p(Kbf_xylwz=-#7L8V#Psx|)w?CeuQ++ch~}w{lGz+@7GQ@6!svRXx'
    b'2w*}szAh~cN>v8W7K<aNCYP)f?Jo^;2FnZV!E(z-oc9wNQlb)B|%0a{F;qy-<9*W0ry9K2tvFKlwA^tr3Z-{^|^tv0MM4l8H'
    b'l5&7s--1ray+%wCvBo@!-$gbUffhvS;Qzp1I>xsQzv6rykGTG$z;3{h3*hXKq_7>ycsw((v)jO^aCzJ_ZPr@@H;aHCy#DK={'
    b'w`%x#Cy^f7>f>d)MEdi3IB0At+o%xwqE^f5pZ7Judrj<xk8HO={+s~BQfy{7VE1n3NgzBR3-OTTVBs+~sKq=lXjAi$rEq#i('
    b'd1bWIL(P@4@vE=nT(B=~(nZ+i}P)Oyb*Wr?1u-q?L?t5XmpPHXHGy}_kb!3H?BhO79(PVxW&;jm@fEs`Hd%?I=v3{Sj`wi;r'
    b'XZR>@tJa^d_<kyU?4hRrqbs<-ECuvORwHkM>aLnZKB{y56gttj=`mko@sBMQ=c5PT4ZqXQ5xtR{@=XS!FDT<z8sFboh~<Y;K'
    b';E<}UblMOOJMqi1H0{eLb};RxGUm{34?`4_t52&B9}1Qsa8u`^mgOohf{9ev>e~EWPe+--@B=9Z`z?R5onLC&$p3gpPel9qp'
    b'IE)fa_ZTT)(&LiDNYmCK>|Ys-7C{sLITPNK&KmdYg7XXtpD?;xT}!910l%j*^L%E3lBn8erTBjln+Cl>*tXS%Ow1KGFn70P$'
    b'$zsUnG_lwSALL5#q<-dQmksw~U4AM}!`c#l+}9?@!%cUI#-rRP9cICPBWbl|dw!BD?twOuB~&2DLP5KY4PD**YC&Mqo;BP%o'
    b'*Y1@8da5a4%>CJ+DBhoJM+fnD3V*(f_$12xgV~FJ399z&FbD`B-031bUBCO=;43RaF>kXJ;u0vV#%`qdx3^G3+Xs#fET5P7m'
    b'fsR_Ax-vNzg5{Wa3k7{Ngcr{iohR%uqf@neu%7uWXts%a_%1xV`=G4jKm1}HU##PcbzHCx$@ZtVWYY1VX(ypr2OK=BViW=7G'
    b'3O~PY0aR6jn_fz7l5vfxlq^U)X>R1))yx-g}mr!#q28)v)JUMk-aZ54{5PyTk$plS>(GwvkyY+iUyRisjav|QmURuwQ8&t-d'
    b'T0`qez$0Ysd2*<b<zHM|#arRYe1IQ&9`|Sf)c{YAjU1qvgA=VkJ~CqReXYOpSs0UW?U3L5Z@VnI?U{w$`654jH-mo!)iR_PS'
    b'a7lUZj`f{f5a!1r`5B5EynU30UUI13Rsvt|tTwkm&FY=(|~_Uwl9p#2``_Iws=n{6VfmhWmuACT9PeXG;^jGT@9mWqswL^9h'
    b'ryaW2E0K_eD-nP`;vK2px)opS;hH3G8;J{N4vWnoJF&^6X?pc@LR|XLFb%w`ayhm>~_B_`}zr23WrheNp^dN1;E1wboqD8Zk'
    b'fuj}*5fBPIPvpCxq1SvqS@L&gGcho~Ce&|_*MXI^P>IADr{^g$)s_+808hLIuu8-88mGkryG8*(q+&SU3xL(5{0q0LI3nbc*'
    b'$2RSSltlH-eo3&>)6t3cruvyJ8iuU1Ffm)kdDQ$$G4zMh<ERu)>gM$!M@Sk$I!gjuyT-vnUpw5V&`DRefEJsw{oMq7a0KbF1'
    b'SqFe4Kj#iZC-a;Q5*<LC?$V4c~$(#?ePx9F8nn%xci1@B3kMuVEIGR_EI^vJS8kX4T}rOrcsEowN{JRosN=)7u*ywh!`sAcu'
    b'm{$pU#V^MKrhkKq*R<O#4e&jWbx)sbeB)19z`rrb&B6UTegQ~DbGnnYUa2dxU*Aw_|%CVwW$Y5WM3gpX!M_bl1nnICz*JEk8'
    b'VoO}nW2Sg(S62`8GWjXi{mi42eQSSf>5#FQ*KcOv~^iX5yZvvY2mxw$4xqy6kJm$!6pvNzeAFTXv={^6Efq;)p<p}diR&)do'
    b'tWx_IjPMIa`18OB?<IX1UTQOXG8!l>(~4PqCJgaTQjvn>A=ywZQ|-8tV5E&B-mjzw8R(Ak1CZ|v1)+elkHcd5N_q^bDaaYB$'
    b'1}_-bI`=nRW$}(#h1IU)35s=e*;FG#sX|EEd@*3AV9pnq}_e}dqFV2Obg#;T6n*a;Qi|U`}OS41d4u}3jf1tvp*FK_)XgIkD'
    b'+aTR9(CY2YqOc`k3nVe%0wZeD7l_?oXrcxC-?hp^a}+=PnA9zriGU8};&SYS=A&&fDyIAHk!&&0_Re&A*3Jb35Ygg5PhmL4H'
    b'&P`v^|!jaJL6YSLTLNRJIgA1%KA*tqu5vgKdU-!JIzZ!Glpql)K661{JNac)*&&jJ&m$P+y02hT^<&o5B%ZLj6$sOH}ns{Bh'
    b'c1bjAp_zM91Z2;gu+KJ{CAEerkv<^iD6(}!-s!1t^e2GA~3>T`ZB`1q6;I6Z=S0b#kiKs}^J}mb$Qb-J|{W-K+DEcx=wtT%<'
    b'^Ba+c>>G-v0Xj<^5~wF?b&qSb^y~wuJQW=wCOIMw`>Fq;5OENrjgByxBoo?;)xpkBg~+r9To=c1aVw^!Ym6s`xn<FcRD@23L'
    b'J|ADTn|4cAQmPP?(2%Rr6w`p*l6#l*vHCaF%HDmRn)@PwFNmA3GX)Y64@n{>jT+IwB<~88X&qgSDpqzlDF-oc|cp~h85d~eh'
    b'rekshZHmjG|v0s#*Jh=InZ^`giTKzdTi9#1_}CRy;nKaRxDdY!#@%s%!(<aVzT@uijNPiPgi-2&7-j-LR~!ur@Jbf1{!FSnn'
    b'7Tcgv2at%KqM`zfmhm_R+}(9>4DM_yUFyYg%I3;&*Oiv!J7i`u(|>u&Xx*q|i#O_~du-!CxcXo_&9S|w)RVC__LJ>Yuv`tHL'
    b'#=;#ddZ+|h&FNXPmVHVhY7z&Mi+6p%<lH*dX8hJy1sZ@{_3s&d`a2_gTip?f9E3q(i<7VU#S4|B)H5)?*TkKXQn`{xI&?`$a'
    b'6tVnA1)Fw)P*E^knFK_7=ETGbAS`*)%JA2<#`w4HMdMLcwa`*2G)t^bp;?BtXt~G)a4ju~*w}V`?ViSJmdV>$heF{l5$JNXj'
    b'8O)G2D8+0!#G#MhG7*|K?!qI8==LhrIRfTzBX0-+7MXsR-n9yJ!}X~+pogb^TANHP<)P7Jq9eku?YNP;!M(jelf5B;PuMgEO'
    b'a`qD~vfr^BRC*SAur~cCda|->EjDTG8@w08>^5f0j)L_c`gzzy+a;38&^DiN&h=koM~|X%vZy-GLg#Y_Ncb_mK@~&qDN=PX='
    b'?qFhq-1LH<@<d-$edIbONf-j|Q{6eZ51_&lO7j_&hFKacuT1UN*4Q)D<ri3<_q5Is(j<P=pdM3@WF<`8*KQRqUHxHy!L!}sD'
    b')J`U^qhq4`}$Dw&~n4X91dHB9Kl<lxS5ApMGKMws<7`Qx?0W05X%x$IhmLF8LP!(!0pR^%k-Hucqrk1!{0qT2tiQfej|DKtE'
    b'Z$PyR#@s!S<OvCO`w^}|wZ8`(_h#vJ39Ft5?M3-U@T7G^<I7NH?@R}J1?-It%)@PcWmkI<HbSrEJE2L(>P1V_D);cXf}5h%x'
    b'0Hsv0t^q>TG3#p-L?}%)mo>ChqZM>nN_t3JwW@uPVhRav9dS_Ot_!fQtGc%r>*X8kYF!DQP=KNmnLM~N@Fepl}^;kO^^3`eZ'
    b'By;nwLpvm99abMZRtXM~pfxC=SmQRRV=>;SDH*YZ-;THUI#Zt>xownfgM5pHzKfpksJLB*b5|RJC^!Bh6{$YEXfI{%xq-qcM'
    b'~gn~thH5KJn0rmjArEgei#@uL<>+tqlifEs+NHQtGnzz8(5*Ro~YclpI{=lO&en$Ds=#s9c>V!ueMd!+(rb|eV2>=yDD82X3'
    b'HYI+SZ79&I;z5$Fse;E3Fr^fnvD=~fvj$M`K5ePifR}R&m2K@XD&i60y^KD4v>I-pY>+x#a^p3xJF}0~~TKFQTng+_^Qd139'
    b'FnUdu>-JRMD^`q*nO*hVDQ29#6`o41cd&ejK35(9EMuf6UQM14eA<8v)a>Ya%|MBG?^(m+C?9z0RiN9|E7dZN4M9sf(w5WsA'
    b'z<J69bn{l>ZKwxpe8&5XmAoLg<OJmJ<IE(7O$D@Oa+xG{h{PC;ZW<zOqV7A5j+Ck79sW>;M!j*`$u)Ik7`jrr(*Ll#pDyg;N'
    b'Pgl{B(-NkEslNTlC>i4@$qMdVHHQ@GS!91#tKc2CCb@;afoS$Ey9koUON1@Gr3DXP2CRyR7yF?0f<2{4C-1djdw^DJZ|+YJ9'
    b'I+@jJ!uo6!kxGDLq=c>jFJ?1%FC-ZUbADAwSnA>0*^?-)DtAtmXv6qzre@@;?HV?V`5qddMZX!)@%?q2-S=cv4&4NQJ);r?h'
    b'W&=>Ui+n~>XA_fTHp_sN%uu+kL9>K<<bi{78BQ>Dneb(EC<wq@cKMJR?9nfrF=)x%NY{^D(cvn5K&`xEc@&bX91<!$9YE~}1'
    b'GSOcHvQXa(EETIsM^8=&&}P=1h$_>$ID|DZxB>NqX<!jL85=Yj3|Uchz>p>4V1^^}U_2#aPjEcV1u7!^WHAt>bJCb7y(giM#'
    b'Dc+k!>I7=h(m}^>;sT_>>GGG`z$q+FX&=5mig^aZ#X7-OdBic{+8e|6dPM$csS;W{HvC*G1?pn0GA0NW3V}en$Ni|z;Lm|eD'
    b'}5CYmza3sUE$y^E#W^LugeU<Q~F+@hp)=(`lJ`ZZqr~svXfyDRPg#OP)0u5b}C0OoEw&j#_G_=7Z*5!aa%^lV?M*<dURY@Ov'
    b'6?dfY#P*;AZU@OR0x#SMyo^mo3t^VfF%1#D;3ETVN4P~uBETMS>-17E<Ysth43D?xBV4+0{aXqyBX7gef|l{OFV01sIPbUYJ'
    b'SjFFy%01k_|$go`LNW;Qpv_@j=6+P`)ShCq>JKlwCvg|`0-ZvyyVV^4$=fTY0)4s8eYTpjaC&y%uq26QTDXeK-<^B}f<|#|Y'
    b'V2*TCh-JYX6CjVdS4eYNVpi2JgGygHiipE#jHJWd^B$OihF@p)W3*#*7icll$<)qF#hz;%HvBpjHVhsyz0wu?+}1kdx8NGTQ'
    b'E2ie&>9?oN^_mrr`I*YyphqlE9@D(ud9*<C^BV2nAMC1q`Y-g@cArO8QTO1p6`<JXMlpu%T{~WI!gqSAJE(rvI|3gY6r;kPu'
    b'}S<`b`FKwt?7FJyWE9o#u94e5jmmo9lQJ*f+W^&o+kH<&h1cU*r&aJM0f`o)(z8eOm6345l{5z3fAXqKL_|8NklBC7ShN;SA'
    b'el&J!GYOzV%3+!otI=TVnqfX@$$GU$loxj@xjM{VI58h`uxPKHY1`Booiz>)j37NtC|<AZj4Xm0>NUc=EMLsQq<KZthe9J}a'
    b'+7+>IMUt>`rMm7sODpn0n=-Td}FSFD_2xefi%=D0dX#9!E!YMMu!*(~J6w+#pU{6}s|22HM-%INY*F`ZJT%enQt9%gpe9cUC'
    b'!<YogAXDmsu&T=>d77nra7aX+7n+<<tV2%)v|DC-LuTwN8F8nlmqK5K5o$0`P4ixoF3DHVudEi*Kssp9KvrEFvRE$VQL1X39'
    b'F^(Dkf5iT3eyj8+Le@1@H3}wX?5^4Q|aVX?pO)F)jn|#(tbPXu{aHrxjLvyKrHS3o;Lx4G8YzXbeXOK<i!eaNKP!S1Kq-_ql'
    b'`Vvb&7l8w(A~IS&5?f;wDKm-zC@v&93?RK=fom!V-1Z>O<_}Yxg^VbDa7FzrUsIxRd-CuJz243{89_9(mXAxx`Uyg(uH?GKF'
    b'yugNkvbnGWlsGwyMST10RMH}hNYsMt3upKn^tuI1ziw{cUb{4f{{7pobVp~R2!IO!y$7#gA*oHQztqO#6-OO0A2N1_&0kiv`'
    b'gKVVu--w7ao$3eMxFV8&i<k7ui(6F=UPHo)6`yhN)d%j9KM>8rz*UXM9jG4i-a9XB2u-8w|MI3kR43SDvH4%ghN8QfXk+HDu'
    b'sy_hc1JwrLJe&OvC=zyDOVrhg!v*VpD|Gf-Ah}<8gMS?8>}P^7zXz=GH(W{mu)g^7X?;Jp*7lRAI6o1r?rkd4Pp=4kW)|OX)'
    b'3-jVSiDzqznOXVp}Kb`3+x-!y7$WbA3+B^wzhn`3=iKq7ZLCbN%3O9IV8o4L9PG}VqdQo_4U|b_E8Mc$4ns~!5O{P^7btn%n'
    b'5~ki;d|v6!sSG>}^J;k18Lo%6vbh)!WpnkE%sKx7za9h;t9b_*m<{n~V6No#ms*sK@q{kK%T|3AFu5n#xy(-CsNqJAJE`{4?'
    b'g={d^FxT%G=gIFeZ`Uz-=d0I2u99uo5t-)g?p7@;#>D4w*6OxEU0bEnK#Iq6_PQ={Kx@%;2`v$79pfArqrm%;c#_wWVM{C1G'
    b'$f3R~cHW+n+L2O7jY`ho8kW{g^+<^xjqZx2KxE{Nkr(!Z1^3;ZYpbxvueRz6~W?za1;<eOS)2qBgXlu2a&}GTq0?;MFBJn&U'
    b'XB3PJuNP%4xWAYnhb+`YVMM9m95lUSX5R0y_!bcyYhPtcI5&*50f~|-3mQ?(-*jX`F^IF#+cEG5AUcMBdS>;EyhmoQ?WO2OF'
    b'5qG*9B>n9q%Mpa<s$W_8QudGu6Wh&NVW@Met6Yy_E>0!36*RBNwkx+BuzP#TL`(C8AnIces1x*Ntq+cNmlX*sXR-x;3LipXw'
    b'H|=IU2&Sa)bivr8A);3gaY0npI7siS<Kt4@T>xcYm<_{v%m_QhA$mC{?%>$+Y-wGbOAGO;w)PBdQo_61gb2GEJzKPPjvn@=j'
    b'6d#1tby4(4XhMk=F%^6U1lnXC&lnINiHF^G{F7{|`-88z%QF$pecqC(*^7?#*jH3)!=o}<6#nR4~w7QBw=9U5?9LJ5q-VjA>'
    b'lJ{5desN_w$V35O;ne8lzr36+dw&c;JOV!p7!E2jEh*nRo7k8q)pg2KZM~rP#b4u+yO4aJC%PeE&|6^r5W-g_^noo9^gtkn*'
    b'!LfBUdJ(fYlHH>dR7A{Y?$U5<;mCkA(JNhgj70EagHS6)yobt%pi6IdPt_3pEKs^;@2Un~C`#jV|C4PuM|2cFZjLMWa<N7SJ'
    b'|1)qzKKqn-%-W=<@9+b_#mS{|LM2&Clv3`LFW*T{y2U6z5khR_-di~auApnKg_UMjxhhMlmD6#w1W}E>x@9Mv7U^e7$eBl`<'
    b'ztdykrXXU<$>VLW;%|k}(B9R*7wdOp=+O8e1@1wdj-1n!*-1>XTMW7?@^nrnee{NC$(cejOn{YQI7zC{57`tAq0GwGlNy9;W'
    b'F~j6not5ZMHpqK1katRe|qbHAw^tfCyOqTFB=<zN*<o+V#oeJ@`hSTp~*vWkAJu#>hO(k^M<BS6rD4t9rAw|3TrRJHo@Uua)'
    b'=oVmcXt%OeV4#;6AZK47o_Xlkfm=XL}$q#kVyEXLYztrBC@`81I&{4e?5JO^ONWHDy<ZE}wsp;wpcC!SNRi;fwa<OFBjd3iA'
    b'@T7SU=%})JmQV;?_RSV-Iu<e<`n+CE7{e$GU7V^;t?&L@4^{+Y=5XlS%mdPE^jdfHh|Fd=uLXjvl*!x>v2@obN4a36t&-vEb'
    b'@E?5=pnf@*4|0KZ0En0cA^=rULTl9{7E{m<DY3cBwH?ZiQX<~?znPL%oZ(RcKXqTX7TjmG%WPy2h>N=-M_8fEw{Uy&ec-vRg'
    b'w((n4XgkCj0sTZf`N(`QPlw7-cI#%cvQPLE2wp?~##)`bR6q!XTcJv!NU*86M1V6q!I%kitC_ukb9TF0`pt$?&Q?tp~AK$87'
    b'DFc}RA{CA)5n+ggLwo046;FWE(B*U8y+IoNf#F~Dn`UHh2%SZ)J&IS$-;L-O8nB`$gAH%Q*y4_S?Exs<%8$=J!s(d-V1k<ce'
    b'$v}cR8_?tkp2e^klld2IhSeurRJoy*;mt&p%ojYrrI`c4k%dXLqt2bt&fmp+Mkwq7CK%g9Ku>13260m9`-K&krXdaGdc=m_&'
    b'f^=^CdeoNaj>ldi5J6~aT$o3V36gjp6@;Y@hiP`>ie`rq`nx~mPLwKzx)zX}K*M>~K|9U7^4z0Ul~OYha003;f9>E8?_hL+x'
    b'^puzSwh!BGT&Mp)f_TOy_qolM0y#ejz;;J8Nu&7JmjRR1UIlCYx2h#L2jZt(C9+M0>B@tEfo4CU`=4f>3)Z0oZI;Ovk#2rf4'
    b'i%iqdG*GHtuC|4m=bQ9@E;V<=JTTLbhh8fGBz*Q;|&xS2TT4@d!d|76#CTsmo9+Mb{tJThX0~ly8=_O^jx`je%UDKLqTF3ey'
    b'}`e+5-hi<&<$c0?xN8*`slmnCy9YZdt|Djk&(2(5>JRK=i<ACWT5O5w10QGkS<E&swZb;3IAIwBQ$RdU5s#HM{STLc?GA+(-'
    b'~F2IcQQ}k56g)x?EiB2~qQjriG3WMmt4AoJD07VAN3Qg9Bq;e^lB_LTmHgGsxVO>;LN~%dymtn;w!;C<m<5(>Doe+n`nsR1A'
    b'Bp~62C1lIG;-HaatMY5baA4y}cC{*W2Fcq3&lbt)7PptPsnI$@|KO~&=17y??K&(7&G=Fkb6jNg6j|fgGyk3GpzQ_UsV!a5y'
    b'aV-?PC6KJz$v#?{r3-a7git<J*IK@AcibjmLW3u=7O7;L}>O7_GFRLYT2&4;9o9i-Xo3$+T;ct4Tse}S!YNi$drdIAL9%0vH'
    b'ycHAXAV|g~~7j61n|Smx=DK$$-m5x_17@ZC*Q6uyVM05Zy{&T9=eeo_CwH$dNjch9`i@ZA>e35)9n*s%OD9C^(q5EebvRpLB'
    b'9r=%`)Q%mBF~WUU;^BVu=*p4JMWBeWgida=8Mwc#xr+A(n{x~Z~Q`IOxr`usmzpA{r?^!b>90OKT$nTI3oIE<Ub>`pV>CdT)'
    b'fmYEDd0&4#|`tZN(b>b1rJ`U-Urlhrln7Ene1^rTRAc|p})}4R2<qVW)ZOo3e=AS+}3onNR#S;@;rV`UxhSi2bCLmtN$y|7n'
    b'BPA(aJaxO(cs-cY$SDTFN^S*3-z_d24P43t1~z#+ctW!4I7o;Ed(sz6qDsc{af{MP7mmY6jIqjiQ=(hJM8yci0}~I$=;hJS@'
    b'mP<KI6g?tzW9t1s)=t!0Wxy5YceO8H+dZ=VWHT8JOt{$^yy+|NumRi2>#LXr$z;|NOc!lQ@|uC+k?HTASQ|TtAZMAXe7LA5-'
    b'Tiu<ULf6jf|)1#Q{dO$suHHjoo0Kvn1BGpqR>-J>f*`G`IX7PX`7ujFTh=7l|=gqfF`|C3;JmT`!XKqnMO$sT?5j>*~TiEbL'
    b'Sdu_m`etjTsAsWcc#^vWZC<k<kJivWYj1qQxM(GVJ>_n(SMjJzrcaKZ}VfFj;?(V0adg<%hSw50B(98<R!@j5z?r*$z`oATX'
    b'pjQ>B{M+-CqTI?X#s09;}c4mr;yroY=#M|5F@%DDSz1Z<GhY9`|AVp@1lQd;}(gtYS0Im0MfU-wbp<6LW%NIg~jT9#|UwEW9'
    b'9{wH{=*#(-_35*o4xR$(#m;z|i?ijcc`DT(@>Mx~Rc2qU;us&vx>Ry^UCa!fzrSZ;_&yMhYOBF1TFg`T?-2PUoBM><;lVPqw'
    b'@!+03!tkQAu16v)f%(!NZr3<B#(hW9W>9%h+ffUkJZY0iDlU8gPd&ZrIcg6%opor_<HHSUh1)4iaj~J%eJAKZ>V9rPc~Hb%B'
    b'smyA^m~oL7J{YK#;V8m#|{!V>m7h^5RCD!{w0N6(Q2{t2LCWK^S#40YY)Hnu;X=s+K9T+I4t}86O}j+Vsk$)Ln!o+v-LNjzm'
    b'?R?ZC-Cki|ZR;C0{zH91c{tSZ=GmI{Z1rcf<OXhR*uXq1Y#9G2}^5&1Y2gCB~*L5A}$<sdl9GWmwR3sd-y^#m!A4oFLUQ!Yr'
    b'|3>EQOlWVJu?0ygSCvAEUM7*FG>Xjr#POy5cjoKe<GSSnT*Xaj5dmuC&uE>ad(B*jcqzP|!V*e{f;D6hTcxF$7Bx!z}PEI}#'
    b'7QqFlC=Pjkj+4_7_aFP+)&B(p|IGS0n|oGT8J~$}g!7R=_BBY)rqYe|?qtbgpCh9P<aMU^Wd9fGmA!5KgQ~%x$p>d9UKF0dW'
    b'|q`uqLilfDYVrFGo1ow7i>dzO&6w_i1)+J7Ekux4)zW+kHO!kXMO^mnS2hSFfAIX9IWs-I(s-+VZA&$ZMm|;n2_##)1Z_+81'
    b'iIe8H-y(^}5JkYH30zX)lq^8)N+6AIN3#&<{97r(70XE(=|%1~WNSF#~=!-?&&$&7A8L|6S-FO|;H)9-?)(_xrihUr0gL_1s'
    b'*xoB676w?6;>*vb-n6@6>P7xYn?rdh}$^P}~ruA=}zt<}J?t2i=vv(U|tlBSl=;h{-l_tY=%b~V_o>;t~w|5UTG_ZHg1Nk8Z'
    b'4bToX+5`+>rpwfyYI7m0MJKdFzdfGhG<Ow=kING$Y1bKYC4GJ;{(kcia7#A2!SPVM>%^W3Swrqy0u2wxF*>ItKUdL;FY<<N3'
    b'@Fj-q>e6S#tb~k_#U3Y(<UeD;poB*T15i~fi0o#@V1;4{|5X*@SefYEKe^F6Fw2v+@M@a%qA36;Y3}~&8#rd)z+oOmp<%M_W'
    b'|=8G&Y^11g^y#KDXiPDLet13$9C|`_S<nC1%1gNB!Dw|FehURda_s_b4GyTzYE=qBLh`4mi&0B+xy8N%AqD9KF%yXapQ#<cx'
    b'JH;28qtb6hL`aqipX_1MMXXiZuo$B2Rah02!2^FKzDm`srVHg+c9tK$nwhTp4~2<@OPl8oE!#DVIz}D|7rZIkXFT7>YmM!1v'
    b'O9^)^4br8qs!0x-?fEC73nt$<`^f#zO~EzoBZ=<g^~=}@N5BawaD0SEogX@6hwsjm2RSBaAu72xtQ^TBLxK0p9E%?BvfL-WC'
    b'f6vBRCH2;JUemZY%v5+6hHlv-TS>_jNi}_Qt0@&c=l^1{fDEhx0cf+<KZ2{%5R{T=!0>8d{deYpDXKVCbRMl><mAZZ?b<?b)'
    b'q~#OiJU%gB`9vo4x^e>i)4f{Ko>JxmVNgp3x{wj=u-54UfzO{7dU!1hy=+M9O9T4)HQh5M^UVwPnI>mIj3+&t%-x~1#rbdS0'
    b'ad|Vvokyz+2J8obsSb<S{~ts%BGL6^TeD2!9!Cf>LgGpiz1pu4ID}I?ayLCJVo+;cMqYV^+dvHs$UPy)3eeEjw~%^a7+Z+`e'
    b'A|MxV8&(u<J+|oS1T?(K8-1gI_I87bYtXlL%t)iBStIUZMUPBnqKjHU+yGqd<f!)KsRo$`Vz=XzyrWD|9;ytbH8lnQ0jpqM='
    b'*YXj(a*_LO2Z!~%M^A>PBQ2Dgo#i7eno!+_+-P^WgZV6r+bS#pUcT405HAPN^+3WmK0WJKWyON1^eKS^ffWWEZQat}=&8W9;'
    b'BBr*&4=$;|kHW)VD|9#uobV0VtIUg6a>0hH<(6-&+A3A7{5go?E#eB}lnl&1;TIC^T0UPrqpR<KGJZCFK_pIk=e)6#+xGC6+'
    b'Yd8!||7;tYE(Ab>cIPKXR9KQZ6V+jJQuF!ZhL)BtFi^k|Y}Xks{~b)fL=(>9As3M8$8Nr;=}aH{!Yq<i?3U3!VA}NyCGMcfb'
    b'N{(o+D_}5cQjj!Oq}V3pbF*8C2_IMWP%3%#cnnGJ7JBo)r1445K->eB~=gaF&{y(I8SjFGGjxXX33aWdUh;En28H}_W$r0RL'
    b'6^tP(0p_Fs@waJqm|x&@L^Kbl*tEn`YN37uvG2bYy6mfy;7eUv=-pk-FPMpZ}#AKI-LY7e5cGawoiz;K<b1=FmQYGd)N03s^'
    b'5A?J|p3n{{LqH;LqNNz*2Rdn}oB3WtFNLfdee<(aa~>eDk1jA<y)Q{VZ2<pVu8ye|nTZYRyuJuzQozj&1h!?h}|ml3piyfAD'
    b'9t2YPYp3yi!B{4#xM$1Se;k=P3n=ColqSBGYB_z*^J(`ELNI27hy+OE(VR9g~IUGPAgb&f&{GCQ#z8J{9;~Dl7O|k!Y1;5L`'
    b'cUP5a4tho5%)k=~$SGINs)pZUz18Zj7nV#AD4YR{rn%(Ba%(53r>Mlc4D{+@Vi?1~sETY)mcz*}NGNLZVB=%hJ?xpFAhpM6v'
    b'zl?sBjo(cu@>TvxQk{mI8u5kMxA*YPMUiFb!<<XtjY=7E%TDDjhLfkK`gXB;m{{*sQQ@*6=ggg;``OUiLx0zM&q*mC~d$%bO'
    b'eJEUkaL;#;PLth`(gkE_lKiQXRW@8@%PD^(?esv(7JRC}(CtYO?dp+h?&yyK-jK*qKU64ZaS;u1?3U0^%JUO;;^(LX+%ghV*'
    b'GX+_U0?g1r-;&QP;qfwwrd8$DUgM=$|;#*qcE%SJW`z&vOHnZ^<oU{(yll}vhiKNP0KlmOc@WOyP1>)Wna78!5HP=4?NhVmz'
    b'e?BI);g+yrWr;LP!RTzjB*0|>w56Ejg><`gOR;tE!3Nl{w_z0cr1~Z4?ZK^7A^t?vAHp9UR)|ak3NYOg~MKDs)t|w)G@SEDX'
    b'im#_3GgPZNCw4kR^KP1Yp<hpaJ&X&wP~z{&Xsp2!tKq6W5kNQ+0R)?Ep_vl~Ynf>Ws;^nBCaz^L7F)|O#8KCTsg3pNY~5llm'
    b'#rID<16Mk6_;GKm`I}tBFqQ;t{gFbMUp{eivc-lizkr85SDH0K$(JOHalp-4j8SL0oC4w=s9{{o99}@X;By>DETFl%@z?R0G'
    b'{$X=#>5X^T7eRpmVg#!NMhE?HVGo*%}4-Hd;Uc*Qmrtq@#dNv}%h47lIe@I#gpTpfgN;Z~2JoZW|m4cR|eNMku<MHz#bz>WQ'
    b'y8VRuf5jFNU8;f2ID_GE=*Fl&{S1tdm!8s4o~Dj)EuYVDV!kP)v757BeEij|`p%0A_2*JJbuj_TP7oafAg=M1}!lF63Ys<O`'
    b'1lXe6JXEcrpd2THCw?$(|OW(;H3XU=d7i@%wR7iBpJ0G0G_w(#5&f!ZpXPj_&;>>LZ1t9{3+N?Xiton4;7kL#WD;XIeV1HH%'
    b'S~Ld|bf%|rPE9|n=;4;F^~~6#!?yr7!uthp85pZHtbH+<(3EAJ#{%sJnIA79^I=}l?MQLzxiEqqlGQR;3>C7|jUjHAL#zvWA'
    b'ENU(MAMZ+G#`iP)MUBp-myb;7%Ui`%ADylYZm+<;ZLkV1)5<a0P8c2q-f>Q+F>jPT!P^Ud5d-$lJ3p!7<>$JP;_3M%vxZn28'
    b'dZcLNtbT9snu*rs47e^4VC}o+k?OM5n+xG968JrPX7Ern|7QyL@|a?zY0<hiL4>4p&(Im}dtDQikkB$@S#wNy^!TG=8uskLq'
    b'O<hrL0^f&qFZB?A@6ZhRUJS`#b$jv~c+s_iYdC_y#7Sb$BkG#%bE*^9hC9hrn+0OXO5q`<Gl3XYElTD9YV&z^-F4ofD30L}Y'
    b'h@uT_%-&^s5wG>3&E}*1CK$(Yt61<k(NLP*+_8+@<s!p;F(QaW*2G53>U*oN!q!pW%JC<CqHsgZ9xu9TPyJKD%GX!WJ-DxnT'
    b'QiMhPD*K8mbcAO?c*)g*)Ofu)oFSNhCYbXc+N`3Y4rK~aDA9Xu+^QeS6awljBr8~LKR_27!^#lXl)N@vQ=2-DM=M(?p3&mRr'
    b'YdF7_9l~%AQQ0z5}QeJ&qpWyFm-`vKv+@c{KRlmPT+QC1y4bokD0GWh+sd|EMRiF%TTqXL(Q@zcH-+NCtyGr@&b}=q5VvN7F'
    b'_9i9l!wIFBWR%G7|UwwCgo{h~Vx&R_Jdt>V^E2=KX1&0i1OTbp%&56lQrE?x$+emXW?^-TU0wz;iQjATddLo4y)-dD>^4btY'
    b'MFs`qAiZ{RMl?o{ti_3l)ucN0}fqfup}b34z7=V-xO&(naR&)q&>&Evo+n7_etTv_-33Y`F!)!ZO4s6I(li;y~)yec80Opl$'
    b'9%>STOY?_XwkRsg{p_4tjJ5s1C`N*0715E8-{RL00q&c)HNj|OBr*-(WqU$!V^_bUs%xm>|#r>SZ;S*bZVw2CTbp(U@%)~s2'
    b'-<XL5Kp}*K-gn@czxU79sgQ3zh$5gT{o=uL^T7^|bkG+MrkMDk!QV5Z>KAJ|>3s(t{9i3=WadN9l``bGq&@WT-@W;!B)PbpX'
    b'4%m!i3Xj%-?M$sN$U!eChL)Pf7$?q@cUagfF;iG|5VxqPGyPv8?!fCsgfiqyrLDI<@Is`?SOr!O%aa3JnjBAt(mQoqf>ufhl'
    b'vi5peaN3QxDp~{K4erZNT9jC#_Lw>kWU&-a!2_>FSrt1H-jy2aTR2t>*}tGfR4xeEAzf*R7TaGU64BZfr(N!a%bnHoIT)a5A'
    b'MfM)9O=6umn@K(NQ#e&RGgPrS~>Ga5Y)EAKHpc9+HkaW*z9Q1DEY9n(OwU12@|2nNpq&$q+-Z8Tsbfs_01yD5BTQ|>h-_ES>'
    b'~AY>F8Z1Z8TE#0NJdPr}vo52<#(KOgfcywrXonab)OfcIVj3v3!jgt<yAk;ECFWeRZh!F$ok=8A#y;-&%vAzHuD4YWkw9GFD'
    b'NtfGmC#I-oOtpHs0Lc>t(CY<l840AO^E7mTrLKT{#%eH<qME4QB53}o+mQwz2%SXqWPyP-1H+f>iSSEtw}D}1k>8Z<fL6$gR'
    b'Mn<LkAsRbC`>L_WzZ=O9dkI>{357#n_{M)uG7w3vAK9U3Leo?*@4$lCSn@NLmsgX%+_Bh9-xiqW~P_tW{EVY+Oiv1%KzG4%2'
    b'(sZ@g*#Y7)ky(G7tFv@6jfd8ZB>W5`!t;9m;dc)MvG;qLNJ)5ZT05)uv^&S9!m6Gta`6;l77FEv%&<hj~gjyN2DTx)zjk8oP'
    b'ogM~;dqi&RpI`zWoI;B5<Sc&>beB_GB#bh&k7fQ_kK?C$Fy^Y6)bY?nH<R)!rR%LZ%EV6*jPr}E$1@CwOnY0q`V07$NPe{46'
    b'0$Nm+C5-S7LS#5Bh<o<U&@o%Z<ixM-_j;^lOL`iI{a|vUXvK4`Gy7T$jkuc8&*=($xVol?9|Ms?$kBhh2t!S9I_i@oIUnlWH'
    b'y6Aeh&IRo;UhykMR#z)ymL#P};};#|b3alHpLDdan1k#F*Z5rq8Xa#q>Fdw)4HBMq(CiSqhBy4R?P3A?ifFzQEDxX|Pc`9y('
    b'Mrf<?w5T78v7f2)Wbzvd>#jz+1&|@3jXgw->N%v9Y(e@qsg#p27!h^<60P!IGZWOm^7jvnMNhmShw4Ux02e$D>s+}kMgCMeX'
    b'G_0v|+X!p3w)O+eN-!@^fczgWZ*GnS)C>P}AJ>-A;@}l4FPF*u-3nXTyxo>+rGY?I5knL?k!H&Cku+AlnYj4kKZ`Mw-I+1Dq'
    b'hJ{Nn9YZ@q$lvMV84U&L(2>x*IO?M*^YHQWE-TW~XbgFr7`sXg;*^^RLNFmeCRK9G;hw?KKGbXA=RI!jB#a->#n-wB^=vFld'
    b'15Mfcp+hLYnL6J7c&Y!ep;!XCb7eb6u4$hEL<^s1~p@rRBeA&OgzYJD`Ojpel!?d7zFwZ)e-S7avY9<C|=q}(hOq&AF53K<~'
    b'XeRmMbwqFS{v5m+p{u7nsIl1nMWtFv7Iw5>EIr4x>&0*PM%eTYP<5oU&<qBKf0C}9;L=Df)!jd%*>xagcz-+EX-E4)s|JGm)'
    b'#i+5p1t+wYL!`^tE&^$^88xZsx>WTmAZqNg=V11G~>A>(uwvWT3ec5os;)Ai0uqV6KlPG18AKv2_IB7p(<|F#wbop*u(4S3h'
    b'$RLHZMuxAJUu6eBW8%HPKfM?l3QOp4UxV1QDI>ut)@g#EUf}G))y!(6rk9rZMzjc6hYk2;I(p{cz8qliG@P9ee8Ee3|9zNM;'
    b'4E49f#HCFN-Nt#5rus>nD%1KOa`7?0+A?syFhTGQ;37WFD+1=PIPrdcML$r<LlHr+DGyM@kfn{3IAlP$V+vanXCgJytJvm^w'
    b'pSqVdNW00NTv}lwJZlBEY{FtH9$;G&y(CWSyCz$zdEP3FxtHEv!2iq*V7ovf_)>!mpt_qtZ`TlMJr!83yz-kpqJ@LLINDPO?'
    b'dz4dcin;`{)fQ!sut-n3G1@BR3!3+cf$E^yqFDM4n#HZq=1J$_l}?{2_Y60W9prOAC90_K?dB2HK&>7$Po(CCl3-3qoRVE}5'
    b'fZLiqFZQt_ml%BGRs@D%I3v14BT|mOzyBvz5W8TnLujK*<9(<`lvTcqTs^m`pfUjty!mGDL1Or5vIkAPdl#YJLk2;`CqJK28'
    b'j}y;k$^Fxcnnp-1PHLm-|v`{sb$isADR1acRgx{uA0wzE6fpk@mWEir8<VE#fR*(hP^5)l02B&O#|kg(E*39$!W#{|Grh;pA'
    b'W>9rCbSbz+P}G26Y@5s?x%jKBV#d1Eo@Jo>F~*t>sI_iiz@x214FC;bl4jElpm6SZInN^C}YC4o2Xp5BrM90WSiuG5;^dzuu'
    b'%(+CzAKNN8;Rl#+X5zUg+9tN86enJz{4Q|g!7z9lzUjfvB^>Zq8k?5<ZS<<F%*OMSDRV+fbKr70ZT%i@QYno_ZXfJAJ4ud?b'
    b'=MYGO`opeq!A5BR>OdIkD-)xkB*kI3`Yq4IL%`FeFNBAY*Q*DFG|_UEze&=ZSpC^Z;EU9LqOl2ycE&Kj#B+1xk#+*nS*kC)B'
    b'?JqC;sQT7h&5bqEX=IbEL}6&thBHI-BCQqxAkTrs@=*Yb)ku4<8>G?np#@mlW4l^yR^?@g~6~E9m_(O<`9g8COi)wLJB$&b%'
    b'v?e+3K)!vrr!}A$lO9E^xF3KB6VC;8m1jRZnX7JUap)(r8mL=WB*2K@1a@3%dqU94MEoTsrY8a)L1UOH8XFnaMR<$X1Y}G-_'
    b'U1O2Jvex~8>WnTmcSyDlujid~B-fM`O{DvVYs+LX=E#4_M$mBmir>EU%0qo#f;_2V>Ek=K$_PmbN+EW|VmLuuB&RrC-Qs#&G'
    b'8IK7|guwP`uWc~eZ>B^RZCD`eRy2ITHDjl#IRHaXT&qk)BvHx#3)+JFWi!@fV`teYQLEQpWi$!23O~c^nL$k%=<m5H08Rv>A'
    b'DweHyTAdiUz!OCooMUva)m_hKFM%vjJjNmB;K(!P(?IwrBW>-Q@R|RHhWB(POq6m4Dr;bLSZ!*3@bfSw^VyxedbNpBNnN~#E'
    b'9O24rfs_?U}xiEefUhLIl{sS;KfKQEg3gFH3#d}1AMFptQ1O5=6PrNb?gwjily*1!=+LCpn1jg#+{Rga5Y}%!7Hi2TeB?0nc'
    b'@f#v&j=vCx*IV+F6_m0&E#pu{x3O&mH8!QsbW28AgS4gqfM`7K?ylVe~q(hfM~g4)NU1XgUNf!#1QmrXs*EgIFr+f7>Kmwu}'
    b'B``K{Q)Ee-|KHW4gPm|QM;P&PvP3FOC4Cm#|zH^1Jyjj{!$LGfd7UQI&pMLzAicrxhY#Reu?7BnpzlC^<2@adiago6?{9=oP'
    b'Sz^?c+#b(3(5{`PN%E?f`+W0a|hRMZ1rYr=Vj`tAJyJ!NFA%0{A$OD?393{;-30!ARV%(pai=2rXH)z%q20&ptS%Y=+nI1c&'
    b'5@D5h1Rk&ehy)=pYz*o540>E7B}-<C$!F~l$Z2^exe~i<2Mu3f2}?nSC>}dlNr~DmO6$TWQds`cQsGJY*2boYp8~hjGjw*zp'
    b'r_s9aL;bDfLeHrXhVD;^HCsax}rgS!m$YcoW`nYG3~rjFtKa^$x(x6t@c?@$E+vo9q^{?wD_VZ@XzV|1<5>$hqiD)Ky#RI4+'
    b'js=TA7Y{IAq}tvZR&CCPrvmG09g<vbl{rac<_P+hPd5NP?{$_*z+WyVy#b#TFpQ$&0pBimzeFXqHj3`<j;%zS?!$BarWO??5'
    b'}&Ej7K^<Sah*#r7qj6O5fowu^)AZA|+=AZ}KbGB}K>?*pSX+;mw}I!#+UsV@fSnfP>^HC7_6>(y46i(X_f`SRfBN6VIDF55Y'
    b'gB^fHANqM@HD61R=HJ;b89_i5U5OJtz6|W^Jw5t11*Dd7$+;AmXahOWKeLqR|w;oibx2hW|9@$o@<q1u#5Fsjo9xYg)ig{pi'
    b'iT-i4jn!<|p|Mf4hdse8LpG3dm_p4n-*EE$jXiimvXdqdFV%2KGvE9rNr5X~(oJKA{`~3BP@o$s42opKmWOJ^C^CiGwTMGQQ'
    b'CApBQA`z1WfV6>CRr4$M4d?#i$tU_$}~dsLD@nSaYAuGAOTU_52_Wa<{{H8D%n9@LZvapxuTwy{QW!Y?=_JqmIFZq1wc^U1B'
    b'E(J4FfeSpw*-51WHJt#shpGsGETJdDJd|p92L2p!p$%I}#!xl{n&jkjz^C{)6?4{`}+B?=^QwQ;VY(sYP+jBF84e3z4Z3d1R'
    b'1(QNI75tm{kmMFvBp{X?odx&M#xe31-g(*B?7@2}VMOTI=zBv?O?qXp~&*-GTOf3D;CFVJ3;q!!YTe~IU-<Wqnn5or#vt`Op'
    b'mh&IHTBjOu@(K3Do|K25J6PpfUim*B$8Vu_W5nKp`LM(_}|Lyf1YuN$q4x2e(<MQ`k)xV!HpUIKBu+tj)7SLKl)M6<EB@6K%'
    b'xL5g`Xj7T{zpfYm66Uf9Fc8impsM7Zged7B8x#b^5uh3XUj!y2#J|F{3z`M~SHMi<_gCw8?MC1=<oB=XsQwN8C7uD^e?uDZ4'
    b'?zIHBm}QAT*2_c!a)eX5m=}Af}j$bw?>AD-VXg^`wR5zx8)snW;2M(AAebw_1|3Ifjj>`MmCEE2UQ9x4)hxcbvQq9uFLOY^k'
    b'C@5yB9<J^WXjd0n2o6c>'
)))


def _paint(pen, key, x, y, scale):
    # Halfway values round up, preserving thin strokes on a 768-unit tile.
    for contour in _OUTLINES[key]:
        active = []
        for index, (u, v, control) in enumerate(contour):
            point = (math.floor(x + u * scale + .5), math.floor(y + v * scale + .5))
            if index == 0:
                pen.moveTo(point)
            elif control:
                active.append(point)
            elif active:
                pen.qCurveTo(*active, point)
                active.clear()
            else:
                pen.lineTo(point)
        pen.closePath()


def draw_highlight(pen, size=1000):
    """Add corner brackets to a bare tile. Origin at the lower-left."""
    _paint(pen, 'corners', 0, 0, size / 1024)


def draw_tile(pen, piece, dark, size=1000, highlight=False):
    """Draw one tile with the given FEN piece or '.' for empty.

    Set dark=True on a1, c1, etc. Set highlight=True for corner brackets
    and the matching clear space on a hatched tile.
    """
    if piece not in '.KQRBNPkqrbnp' or len(piece) != 1:
        raise ValueError("piece must be a FEN letter or '.'")
    if dark:
        key = ('mark' if highlight else 'dark') + piece.lower()
        _paint(pen, key, 0, 0, size / 1024)
    if piece != '.':
        _paint(pen, 'man' + piece, 0, 0, size / 1024)
    if highlight:
        draw_highlight(pen, size)


def draw_text(pen, text, x, y, height, tracking=0.14):
    """Draw a caption at baseline (x, y), return the width in font units.

    Height specifies cap height. Tracking is in fractions of cap height.
    Pass pen=None to measure only. Digits are tabular.
    """
    scale = height / 700
    cursor = x
    for i, char in enumerate(text):
        if i:
            cursor += tracking * height
        if char.isspace():
            cursor += .30 * height
            continue
        if char not in _WIDTHS:
            char = '?'
        width = _WIDTHS[char]
        advance = 558 if char.isdigit() else width
        if pen is not None:
            _paint(pen, char, cursor + (advance - width) * scale / 2, y, scale)
        cursor += advance * scale
    return cursor - x


def text_width(text, height, tracking=0.14):
    """Measure a caption, in font units."""
    return draw_text(None, text, 0, 0, height, tracking)


def draw_frame(pen, size=1000, sides='bltr', caps=True):
    """Draw trim and coordinates around a board from (0, 0) to (8s, 8s).

    Reserve half a tile at each outer edge. Use sides='bl' for bottom
    and left labels, or '' for an unlettered frame. The border stays.
    """
    extent = round(8 * size)
    trim = round(.024 * size)
    pen.moveTo((-trim, -trim))
    pen.lineTo((-trim, extent + trim))
    pen.lineTo((extent + trim, extent + trim))
    pen.lineTo((extent + trim, -trim))
    pen.closePath()
    pen.moveTo((0, 0))
    pen.lineTo((extent, 0))
    pen.lineTo((extent, extent))
    pen.lineTo((0, extent))
    pen.closePath()
    for side in sides:
        if side not in 'bltr':
            raise ValueError("sides must contain only b, l, t and r")
        ranks = side in 'lr'
        labels = '12345678' if ranks else ('ABCDEFGH' if caps else 'abcdefgh')
        cap = (.232 if ranks or caps else .248) * size
        fixed = (-.251 if side in 'bl' else 8.251) * size
        for i, char in enumerate(labels):
            axis = (i + .5) * size
            cx, cy = (fixed, axis) if ranks else (axis, fixed)
            offset = .50 if ranks or caps else .39
            draw_text(pen, char, cx - text_width(char, cap) / 2, cy - cap * offset, cap)
