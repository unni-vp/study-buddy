"""Build an offline HTML library from the subject folders. No server required."""
from pathlib import Path
from functools import partial
from revision_progress import RevisionProgress
from urllib.parse import quote
from html import escape as esc
import hashlib, json, os, re
from html_utils import render_md
from mindmap_navigation import card as mindmap_card
from mindmap_viewer import viewer_markup
MAP_CATALOGS={}
from revision_navigation import build_revision_pages
from qa_navigation import build_qa_pages
from flashcard_navigation import build_flashcard_page
from exam_timetable import render_timetable
from revision_videos import build_video_page

ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'library'
READERS=SITE/'resources'
READERS.mkdir(parents=True,exist_ok=True)
config=json.loads((ROOT/'project-config.json').read_text(encoding='utf-8'))
SITE_TITLE=config['site_title']
subjects=config['subjects']
KINDS=[('Revision Notes','Revision notes'),('Mind Maps','Mind maps'),('Flash Cards','Flash cards'),('Questions and Answers','Questions & answers')]
ICONS={
 'Computer Science':'<rect x="3" y="4" width="18" height="13" rx="2"/><path d="M8 21h8M12 17v4M9 8l-3 3 3 3m6-6 3 3-3 3"/>',
 'English Language':'<path d="m15 3 6 6L8 22H2v-6ZM12 6l6 6M3 17l4 4"/>',
 'English Literature':'<path d="M12 5c-3-2-7-2-10-1v16c3-1 7-1 10 1 3-2 7-2 10-1V4c-3-1-7-1-10 1ZM12 5v16"/>',
 'Maths':'<rect x="4" y="2" width="16" height="20" rx="3"/><path d="M7 6h10M7 11h2m6 0h2M7 16h2m6 0h2M7 20h2m6 0h2"/>',
 'Geography':'<circle cx="12" cy="12" r="10"/><ellipse cx="12" cy="12" rx="4" ry="10"/><path d="M2 12h20M4 6h16M4 18h16"/>',
 'French':'<path d="M5 22V3m0 0c5-4 9 4 15 0v12c-6 4-10-4-15 0M10 3v11M15 5v11"/>',
 'Biology':'<path d="M3 20C1 8 7 2 21 3c0 14-6 20-18 17Zm0 0L17 7M8 15v-5m5 0h5"/>',
 'Chemistry':'<path d="M9 2h6M10 2v7L3 20c-1 2 2 2 2 2h14s3 0 2-2L14 9V2M6 15h12"/><circle cx="10" cy="18" r=".6"/>',
 'Physics':'<circle cx="12" cy="12" r="1.5"/><ellipse cx="12" cy="12" rx="11" ry="4"/><ellipse cx="12" cy="12" rx="11" ry="4" transform="rotate(60 12 12)"/><ellipse cx="12" cy="12" rx="11" ry="4" transform="rotate(120 12 12)"/>'}
def subject_icon(name):
 return '<span class="subject-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'+ICONS[name]+'</svg></span>'

def resource_icon(kind):
 paths={
  'Revision Videos':'<rect x="2" y="4" width="20" height="16" rx="3"/><path d="m10 8 6 4-6 4Z"/>',
  'Revision Notes':'<rect x="5" y="3" width="15" height="18" rx="2"/><path d="M9 7h7M9 11h7M9 15h5M3 7h4M3 12h4M3 17h4"/>',
  'Mind Maps':'<circle cx="12" cy="12" r="3"/><path d="M10 10 6 6m8 4 4-4m-8 8-4 4m8-4 4 4"/><circle cx="4" cy="4" r="2"/><circle cx="20" cy="4" r="2"/><circle cx="4" cy="20" r="2"/><circle cx="20" cy="20" r="2"/>',
  'Flash Cards':'<rect x="4" y="5" width="14" height="16" rx="2"/><path d="M8 9h6M8 13h4M8 17h5M8 2h12v16"/>',
  'Questions and Answers':'<path d="M16 11h3a2 2 0 0 1 2 2v5l-3-1h-6a2 2 0 0 1-2-2v-2M5 13l-3 2V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2H5M7 6a2 2 0 0 1 4 0c0 1-2 1-2 2M9 10h.01"/>'
 }
 return '<svg class="resource-icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'+paths[kind]+'</svg>'

def paper_label(papers):
 if len(papers)==1:return 'Paper '+str(papers[0])
 if len(papers)>2 and papers==list(range(papers[0],papers[-1]+1)):return f'Papers {papers[0]}–{papers[-1]}'
 return 'Papers '+' & '.join(str(p) for p in papers)

def topic_paper_tags(topic):
 papers=topic.get('exam_papers',[])
 label=paper_label(papers) if papers else topic.get('assessment_label')
 if not label:raise ValueError('Missing assessment mapping for '+topic['title'])
 tags=f'<span class="topic-paper-label">{esc(label)}</span>'
 linked=topic.get('linked_exam_papers',[])
 if linked:tags+=f'<span class="topic-paper-label paper-linked" title="Selected concepts also support {esc(paper_label(linked))}">{esc(paper_label(linked))} links</span>'
 return '<div class="topic-paper-tags" aria-label="Assessment papers">'+tags+'</div>'

def link(page,target):return quote(os.path.relpath(target,page.parent).replace('\\','/'),safe='/')
def slug(s):return re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-')
def short(s):return s.split(' - ')[0]
progress = RevisionProgress(ROOT, link)
subject_style_version = hashlib.sha256((SITE/'style.css').read_bytes()).hexdigest()[:12]
progress_css = SITE/'revision-progress.css'
progress_js = SITE/'revision-progress.js'
progress_version = hashlib.sha256(progress_css.read_bytes() + progress_js.read_bytes()).hexdigest()[:12]

def write(page,title,content,crumbs=[],subject=None,*,revision_sidebar=None):
 css=link(page,SITE/'style.css')
 if subject and page == ROOT/subject/'index.html':
  css += f'?v={subject_style_version}'
 viewer=viewer_markup(page,MAP_CATALOGS[page],link) if page in MAP_CATALOGS else ''
 viewer_assets=(f'<link rel="stylesheet" href="{link(page,SITE/"mindmaps.css")}"><script defer src="{link(page,SITE/"mindmaps.js")}"></script>') if viewer else ''
 side=''.join(f'<a class="{"selected" if s==subject else ""}" href="{link(page,ROOT/s/"index.html")}">{esc(short(s))}</a>' for s in subjects)
 breadcrumb='<a href="'+link(page,ROOT/'index.html')+'">Subjects</a>'+''.join(f'<span aria-hidden="true"> / </span><a href="{link(page,p)}">{esc(label)}</a>' for label,p in crumbs)
 breadcrumb_html='' if page==ROOT/'timetable.html' or (page.name=='index.html' and (page.parent==ROOT or page.parent.name in subjects)) else '<nav class="breadcrumbs" aria-label="Breadcrumb">'+breadcrumb+'</nav>'
 page.parent.mkdir(parents=True,exist_ok=True)
 page_title=SITE_TITLE if page==ROOT/'index.html' else title+' · '+SITE_TITLE
 page_class='home-page' if page==ROOT/'index.html' else 'inner-page'
 if page==ROOT/'timetable.html':page_class+=' timetable-view'
 if subject:page_class+=' subject-'+slug(short(subject))
 if revision_sidebar is not None:page_class+=' revision-notes-page'
 revision_assets=(f'<link rel="stylesheet" href="{link(page,SITE/"revision-nav.css")}"><script defer src="{link(page,SITE/"revision-nav.js")}"></script>') if revision_sidebar is not None else ''
 sidebar=revision_sidebar if revision_sidebar is not None else f'<aside><p class="eyebrow">YOUR SUBJECTS</p><nav aria-label="Subjects">{side}</nav><p class="side-note">Build understanding.<br>Practise precise answers.</p></aside>'
 exam_label = '<span class="exam">Summer 2027</span>'
 if page == ROOT/'index.html':
  exam_label = ''
 progress_assets=''
 if page==ROOT/'index.html' or 'data-revision-' in content or 'revision-tracker-link' in content:
  progress_assets=f'<link rel="stylesheet" href="{link(page,progress_css)}?v={progress_version}"><script defer src="{link(page,progress_js)}?v={progress_version}"></script>'
 page.write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(page_title)}</title><link rel="stylesheet" href="{css}">{viewer_assets}{revision_assets}{progress_assets}</head><body class="{page_class}"><a class="skip" href="#main">Skip to content</a><header><a class="brand" href="{link(page,ROOT/'index.html')}"><span class="brand-mark">G</span><span class="brand-name">{esc(SITE_TITLE)}</span></a>{exam_label}</header><div class="layout">{sidebar}<main id="main">{breadcrumb_html}{content}<footer>GCSE preparation · 2027 · Your personal revision library</footer></main></div>{viewer}</body></html>''',encoding='utf-8')

def resource_reader(source,subject,topic,topicpage):
 key=hashlib.sha1(str(source.relative_to(ROOT)).encode()).hexdigest()[:12]
 target=READERS/(key+'.html')
 title=source.stem.replace(' - School Fieldwork Account',' fieldwork').replace(' - Revision Notes',' revision notes')
 raw=source.read_text(encoding='utf-8')
 if source.parent.name=='Questions and Answers':
  return build_qa_pages(source,target,subject,topic,topicpage,write,link)
 layout_name={'Revision Notes':'revision-layout.json','Questions and Answers':'qa-layout.json'}.get(source.parent.name)
 layout_path=source.parent.parent/layout_name if layout_name else None
 if layout_path and layout_path.exists():
  layout=json.loads(layout_path.read_text(encoding='utf-8'))
  if layout['source']==source.name:
   return build_revision_pages(source,layout_path,target,subject,topic,topicpage,write,link,slug,partial(progress.register,subject,topicpage))
 content=render_md(raw)
 # Relative links written in Markdown are resolved from the original source directory.
 def fix(m):
  url=m.group(1)
  if re.match(r'^(https?:|#|mailto:)',url):return m.group(0)
  from urllib.parse import unquote
  return 'href="'+link(target,(source.parent/unquote(url)).resolve())+'"'
 content=re.sub(r'href="([^"]+)"',fix,content)
 content=re.sub(r'src="([^"]+)"',lambda m: 'src="'+link(target,(source.parent/__import__('urllib.parse',fromlist=['unquote']).unquote(m.group(1))).resolve())+'"',content)
 write(target,title,'<div class="reader-tools"><a href="'+link(target,topicpage)+'">← Back to topic</a><button onclick="window.print()">Print</button></div><article class="reading">'+content+'</article>',[(short(subject),ROOT/subject/'index.html'),(topic,topicpage)],subject)
 return target,title

def resources(folder,subject,topic,topicpage,kind):
 if kind=='Revision Videos':
  return [build_video_page(p,READERS/(slug(subject+'-'+topic)+'-revision-videos.html'),subject,topic,topicpage,write,link,partial(progress.register,subject,topicpage)) for p in sorted(folder.glob('*.json'))]
 if kind=='Flash Cards':
  decks=sorted(folder.glob('*.json'))
  return [build_flashcard_page(deck,READERS/(slug(subject+'-'+topic)+'-flash-cards.html'),subject,topic,topicpage,write,link) for deck in decks]
 if kind=='Mind Maps':
  images=sorted(folder.glob('*.png'))
  if images:
   target=READERS/(slug(subject+'-'+topic)+'-mind-maps.html')
   catalog=[]
   for p in images:
    title=p.stem.split('-',1)[-1].replace('-',' ').capitalize()
    mappage=READERS/(slug(subject+'-'+topic)+'-'+p.stem+'.html')
    catalog.append({'title':title,'image':p.with_suffix('.svg') if p.with_suffix('.svg').exists() else p,'thumbnail':p,'page':mappage})
   MAP_CATALOGS[topicpage]=catalog
   MAP_CATALOGS[target]=catalog
   cards=[]
   for i,item in enumerate(catalog):
    p=item['thumbnail'];title=item['title'];mappage=item['page']
    MAP_CATALOGS[mappage]=catalog
    text_source=p.with_suffix('.md')
    text_version=('<details class="mindmap-text" id="text-version"><summary>Text version</summary><article class="reading">'+render_md(text_source.read_text(encoding='utf-8'))+'</article></details>') if text_source.exists() else ''
    content=f'<div class="reader-tools"><a href="{link(mappage,target)}">← Back to mind maps</a><button onclick="window.print()">Print</button></div><h1>{esc(title)}</h1><button type="button" class="mindmap-open" data-mindmap-index="{i}">Open full screen</button><figure class="mindmap-view"><img src="{link(mappage,item["image"])}" alt="{esc(title)} revision map"></figure>'+text_version
    write(mappage,title+' mind map',content,[(short(subject),ROOT/subject/'index.html'),(topic,topicpage),('Mind maps',target)],subject)
    cards.append(mindmap_card(link(target,mappage),title,link(target,p),i))
   write(target,topic+' mind maps',f'<div class="reader-tools"><a href="{link(target,topicpage)}">← Back to topic</a></div><h1>{esc(topic)} mind maps</h1><div class="mindmap-grid">'+''.join(cards)+'</div>',[(short(subject),ROOT/subject/'index.html'),(topic,topicpage)],subject)
   return [(target,f'{len(images)} visual mind maps')]
 found=[]
 for f in sorted(folder.iterdir()):
  if not f.is_file() or f.name.lower()=='readme.md':continue
  if f.suffix.lower()=='.md':found.append(resource_reader(f,subject,topic,topicpage))
  elif f.suffix.lower() in ['.html','.pdf','.docx'] and not f.with_suffix('.md').exists():found.append((f,f.stem))
 return found

total_ready=0
for subject,course in subjects.items():
 subjectpage=ROOT/subject/'index.html'; rows=[]; tracker_topics=[]
 ready=0
 for i,topic in enumerate(course['topics'],1):
  title=topic['title']; folder=ROOT/subject/f'{i:02d} - {title}'; page=folder/'index.html'
  sections=[]; count=0
  labels=dict(KINDS+[('Revision Videos','Revision videos')])
  course_kinds=[(kind,labels[kind]) for kind in course['resource_kinds']] if 'resource_kinds' in course else KINDS
  for kind,label in course_kinds:
   if kind=='Flash Cards' and not (folder/kind).exists():continue
   if kind=='Mind Maps' and (folder/'resource-coverage.json').exists():
    coverage=json.loads((folder/'resource-coverage.json').read_text(encoding='utf-8'))
    if coverage.get('mindmaps')==[]:continue
   (folder/kind).mkdir(exist_ok=True)
   items=resources(folder/kind,subject,title,page,kind);count+=len(items)
   if items:
    target=items[0][0]
    if len(items)>1:
     target=READERS/(slug(subject+'-'+title+'-'+kind)+'-index.html')
     choices='<ul class="resources">'+''.join(f'<li><a href="{link(target,p)}">{esc(t)}</a></li>' for p,t in items)+'</ul>'
     write(target,title+' '+label.lower(),f'<div class="reader-tools"><a href="{link(target,page)}">← Back to topic</a></div><h1>{esc(label)}</h1>'+choices,[(short(subject),subjectpage),(title,page)],subject)
    map_trigger=' data-mindmap-gallery' if kind=='Mind Maps' else ''
    sections.append(f'<a class="resource-button" href="{link(page,target)}"{map_trigger}>{resource_icon(kind)}<span>{esc(label)}</span></a>')
   else:sections.append(f'<button class="resource-button" disabled title="Not yet prepared">{resource_icon(kind)}<span>{esc(label)}</span></button>')
  tracker_topics.append((title,page))
  rating=''
  if page not in progress.entries:
   rating=progress.register(subject,page,page,slug(subject+'-'+title)+'-topic',title)
  topic_summary=progress.topic_progress(page,title)
  write(page,title,f'<p class="eyebrow">{esc(short(subject))} · {esc(course["tier"])}</p><h1>{esc(title)}</h1>{rating}{topic_summary}<div class="resource-actions">'+''.join(sections)+'</div>',[(short(subject),subjectpage)],subject)
  ready+=bool(count)
  topic_href=link(subjectpage,page)
  rows.append(f'<article class="topic-row topic-card"><div class="topic-card-top"><span class="topic-number">{i:02d}</span>{topic_paper_tags(topic)}</div><a class="topic-card-title" href="{topic_href}"><strong>{esc(title)}</strong></a><div class="topic-card-footer"><a class="topic-card-arrow" href="{topic_href}" aria-label="Open {esc(title)}">→</a></div></article>')
 total_ready+=ready
 specs=sorted((ROOT/subject/'00 - Specification').glob('*.pdf'))
 docs='<details class="sources"><summary>Official specifications & course references</summary><ul>'+''.join(f'<li><a href="{link(subjectpage,f)}">{esc(f.stem)}</a></li>' for f in specs)
 case=ROOT/subject/'CASE_STUDIES.md'
 if case.exists():
  target,label=resource_reader(case,subject,'Geography course references',subjectpage)
  docs+=f'<li><a href="{link(subjectpage,target)}">School case studies & fieldwork details</a></li>'
 docs+='</ul></details>'
 extra=''
 if subject=='English Literature - Eduqas':extra='<p class="course-detail">Macbeth · A Christmas Carol · An Inspector Calls · 2027 poetry anthology</p>'
 tracker=progress.tracker(subject)
 tracker_link=f'<a class="revision-tracker-link" href="{link(subjectpage,tracker)}">Revision tracker</a>'
 write(tracker,short(subject)+' revision tracker',progress.render(subject,tracker_topics),[(short(subject),subjectpage)],subject)
 write(subjectpage,short(subject),f'<p class="eyebrow">{esc(subject.split(" - ")[-1])} · {esc(course["code"])} · {esc(course["tier"])}</p><h1>{esc(short(subject))}</h1>{extra}{tracker_link}<div class="topic-list">'+''.join(rows)+'</div>'+docs,subject=subject)

home=ROOT/'index.html';cards=[]
colours=['#243b64','#8a6500','#754394','#2f64a3','#9a4b19','#a63e72','#28734f','#6650a4','#116b68']
for i,(subject,course) in enumerate(subjects.items()):
 cards.append(f'<a class="subject-card" style="--subject-colour:{colours[i]}" href="{link(home,ROOT/subject/"index.html")}"><div class="subject-card-top">{subject_icon(short(subject))}<span class="subject-code">{esc(course["code"])}</span></div><h2>{esc(short(subject))}</h2><p>{esc(subject.split(" - ")[-1])} · {esc(course["tier"])}</p><div><span>{len(course["topics"])} topics</span><span aria-hidden="true">→</span></div></a>')
home_timetable = f'<a class="exam timetable-link" href="{link(home,ROOT/"timetable.html")}"><svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 11h18M7 15h3m4 0h3"/></svg><span>Exam timetable · Summer 2027</span></a>'
tracker_links=''.join(f'<a href="{link(home,progress.tracker(subject))}">{esc(short(subject))}</a>' for subject in subjects)
home_trackers=f'<section class="revision-home-trackers" aria-labelledby="revision-trackers"><h2 id="revision-trackers">Revision trackers</h2><nav class="revision-tracker-links" aria-label="Revision trackers">{tracker_links}</nav></section>'
write(home,'Subjects',f'<div class="home-panel-top"><p class="intro">Follow each topic from clear explanations to visual mind maps and questions with answers.</p>{home_timetable}</div><div class="subject-grid">'+''.join(cards)+f'</div>{home_trackers}<p class="library-note">{len(subjects)} subjects · {sum(len(c["topics"]) for c in subjects.values())} topics · {total_ready} topics with resources available</p>')
timetable=ROOT/'timetable.html'
write(timetable,'Exam timetable',render_timetable(ROOT,timetable,link))
print('Built offline subject index, 9 subject contents pages, 73 topic pages and resource readers.')
