from PIL import Image, ImageDraw, ImageFont
import sys
out = sys.argv[1]
I="/usr/share/fonts/opentype/inter/"
F=lambda w,s: ImageFont.truetype(I+f"Inter-{w}.otf", s)
M=lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", s)

# ---------- diagrama do fluxo ----------
W,H=1600,900
im=Image.new("RGB",(W,H),"#FFFFFF"); d=ImageDraw.Draw(im)
d.text((60,40),"Streaming cancelado na 40ª de 120 atualizações: o que fica no histórico",font=F("Bold",38),fill="#111827")
d.text((60,95),"Microsoft.Agents.AI 1.29.0 · cliente falso, sem modelo · demos/23-maf-resposta-parcial/results/saida.txt",font=F("Regular",22),fill="#4B5563")
# barra de stream
x0,y0,bw=60,170,1480
seg=bw/120
for i in range(120):
    c="#2563EB" if i<40 else "#E5E7EB"
    d.rectangle([x0+i*seg+1,y0,x0+(i+1)*seg-1,y0+40],fill=c)
cx=x0+40*seg
d.line([cx,y0-20,cx,y0+70],fill="#DC2626",width=4)
d.text((cx+10,y0+48),"cts.Cancel()",font=M(22),fill="#DC2626")
d.text((x0,y0+48),"40 palavras recebidas",font=F("Medium",22),fill="#2563EB")
d.text((x0+bw-260,y0+48),"80 nunca geradas",font=F("Medium",22),fill="#6B7280")
def caixa(x,y,w,h,tit,linhas,cor,fundo):
    d.rounded_rectangle([x,y,x+w,y+h],radius=18,fill=fundo,outline=cor,width=3)
    d.text((x+24,y+20),tit,font=F("Bold",28),fill=cor)
    yy=y+70
    for t,f in linhas:
        d.text((x+24,yy),t,font=f,fill="#111827"); yy+=f.size+14
caixa(60,320,720,500,"Padrão (desligado)",[
 ("histórico depois do cancelamento:",F("Regular",24)),
 ("0 mensagens",F("Black",48)),
 ("a pergunta do usuário some junto",F("Regular",24)),
 ("",F("Regular",10)),
 ("turno 2 (\"continue de onde parou\"):",F("Regular",24)),
 ("o modelo recebe 1 mensagem",F("Bold",30)),
 ("sem a pergunta nem o trecho",F("Regular",24)),
],"#6B7280","#F9FAFB")
caixa(820,320,720,500,"PersistPartialMessagesOnCancellation = true",[
 ("histórico depois do cancelamento:",F("Regular",24)),
 ("2 mensagens",F("Black",48)),
 ("pergunta + 40 palavras parciais",F("Regular",24)),
 ("marca agent_framework.partial_response_message",M(19)),
 ("",F("Regular",4)),
 ("turno 2:",F("Regular",24)),
 ("o modelo recebe 3 mensagens",F("Bold",30)),
 ("inclusive a pergunta e o trecho cortado",F("Regular",24)),
],"#2563EB","#EFF6FF")
d.text((60,850),"Sem efeito: RunAsync sem streaming (0 msgs) e sair do laço sem cancelar o token (0 msgs). A opção da execução vence a do agente.",font=F("Regular",21),fill="#374151")
im.save(out+"/fluxo.png",optimize=True)

# ---------- capa: fita de stream cortada (estilo novo) ----------
W,H=1200,675
im=Image.new("RGB",(W,H),"#F4F1EA"); d=ImageDraw.Draw(im)
d.text((110,80),"CANCELOU NO MEIO DO STREAM",font=F("Bold",30),fill="#1F2937")
d.text((110,135),"40 de 120",font=F("Black",150),fill="#1D4ED8")
d.text((112,305),"palavras guardadas no histórico com a opção ligada.",font=F("Medium",32),fill="#1F2937")
d.text((112,350),"Desligada (padrão): 0, nem a pergunta.",font=F("Medium",32),fill="#B91C1C")
# fita
x0,y0,bw=110,450,980; seg=bw/120
for i in range(120):
    d.rectangle([x0+i*seg+1,y0,x0+(i+1)*seg-1,y0+56],fill="#1D4ED8" if i<40 else "#D6D3CB")
cx=x0+40*seg
for yy in range(y0-30,y0+90,14): d.line([cx,yy,cx,yy+8],fill="#B91C1C",width=4)
d.text((cx+12,y0+66),"cancelamento",font=M(22),fill="#B91C1C")
d.text((110,575),"Microsoft Agent Framework .NET 1.29.0 · PersistPartialMessagesOnCancellation",font=M(20),fill="#374151")
d.text((W-210,H-45),"rogerio.eti.br",font=F("Medium",20),fill="#6B7280")
im.save(out+"/capa.webp","WEBP",quality=90)
