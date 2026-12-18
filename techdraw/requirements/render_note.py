#!/usr/bin/env python3
"""Compose a verified requirement group as a FreeCAD TechDraw SVG Symbol."""
import argparse, json, re, unicodedata
from pathlib import Path
from xml.sax.saxutils import escape
def unit(s):
 return sum(1 if unicodedata.east_asian_width(x) in 'FWA' else (.32 if x.isspace() else .6) for x in s)
def visual_units(s):
 # 汉仪长仿宋体采用窄字面；这里近似其显示宽度，仍以 SVG 实际排版为准。
 return sum(.70 if unicodedata.east_asian_width(x) in 'FWA' else (.35 if x in ' 0123456789' else .43) for x in s)
def wrap(s,capacity):
 rows=[]
 while visual_units(s)>capacity:
  k=0
  for i in range(1,len(s)+1):
   if visual_units(s[:i])>capacity:break
   k=i
  if not k: raise ValueError('width too small')
  # Leave digits, standard numbers and their units together whenever room allows.
  breaks=[j for j in range(max(1,k-9),k+1) if s[j-1] in '，；。 、）' and (j==len(s) or s[j] not in '，、。）；')]
  if breaks:k=breaks[-1]
  elif k<len(s) and re.match(r'[\dA-Za-z./×±–\-]',s[k]) and re.match(r'[\dA-Za-z./×±–\-]',s[k-1]):
   run=re.search(r'[\dA-Za-z./×±–\-]+$',s[:k])
   if run and run.start()>0:k=run.start()
  if k<len(s) and (s[k] in '，、。）；！？：' or len(s)-k<2) and k>1:k-=1
  rows.append(s[:k].rstrip());s=s[k:].lstrip()
 if s:rows.append(s)
 return rows
def svg(entries, width=110, color='#000000', font='HYSWLongFangSong', title='技术要求'):
 if not 30<=width<=350:raise ValueError('width must be 30–350 mm')
 if not re.fullmatch(r'#[0-9a-fA-F]{6}',color):raise ValueError('color hex RGB')
 if not entries:raise ValueError('empty group')
 face=escape(font,{'"':'&quot;'})
 x0=1.2; x=5.4; y=15.2; pitch=6.2
 inner=[]; end=x+7.0
 for i,s in enumerate(entries,1):
  inner.append(f'<text x="{x0:g}" y="{y:g}" font-size="3.5">{i}.</text>')
  for j,para in enumerate(s.splitlines()):
   start=x+5.0 if j else x
   for line in wrap(para,(width-start-1.0)/3.5):
    inner.append(f'<text x="{start:g}" y="{y:g}" font-size="3.5">{escape(line)}</text>')
    end=max(end,start+3.5*visual_units(line))
    y=round(y+pitch,4)
 h=y-pitch+2
 head=min(width-8,max(8,(x0+end)/2))
 inner.insert(0,f'<text x="{head:.3f}" y="6.0" font-size="5" text-anchor="middle">{escape(title)}</text>')
 return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}mm" height="{h:g}mm" viewBox="0 0 {width:g} {h:g}"><g id="ANN-REQUIREMENT" font-family="{face}" fill="{color}">'+''.join(inner)+'</g></svg>\n'
def main():
 a=argparse.ArgumentParser(description=__doc__)
 a.add_argument('--library',type=Path,default=Path(__file__).with_name('可调用要求库.json'))
 g=a.add_mutually_exclusive_group(required=True)
 g.add_argument('--drawing',help='精确图号。同图号多版本需先区分组 ID。')
 g.add_argument('--group',help='精确要求组 ID。')
 g.add_argument('--type',help='列出某类型可选组，不自动挑选或拼接。')
 a.add_argument('--accept-source',action='store_true',help='确认所选原图和条款适用于当前对象后才生成。')
 a.add_argument('--color',default='#000000')
 a.add_argument('--width',type=float,default=110)
 a.add_argument('--out',type=Path)
 q=a.parse_args()
 lib=json.load(q.library.open())
 if q.type:
  result=[(p['group_id'],p['draw_no'],p['name'],p['references']) for p in lib['groups'] if p['type']==q.type]
  print(json.dumps(result,ensure_ascii=False,indent=2));return
 result=[p for p in lib['groups'] if (p['draw_no']==q.drawing if q.drawing else p['group_id']==q.group)]
 if len(result)!=1: a.error('要求组不存在或不唯一；使用 --type 查看精确组。')
 if q.out is None or not q.accept_source:a.error('核对要求适用范围后，指定 --accept-source 和 --out。')
 p=result[0]
 if p['status']!='visual_verified':a.error('未核对原图的候选条款不可生成。')
 data=[x['text'] for x in p['clauses']]
 if q.out.suffix.lower()=='.txt':
  note='技术要求\n'+''.join(f'{i}.{s}\n' for i,s in enumerate(data,1))
 else: note=svg(data,q.width,q.color)
 q.out.write_text(note,encoding='utf-8')
 print(f'{p["group_id"]}: {p["draw_no"]} {p["name"]} -> {q.out}')
if __name__=='__main__':main()
