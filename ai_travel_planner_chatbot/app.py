import streamlit as st
from datetime import date, timedelta
import requests
from urllib.parse import quote

st.set_page_config(page_title="Edge • AI Travel Planner", page_icon="✈️", layout="wide", initial_sidebar_state="expanded")

# --- visual system: dark travel dashboard inspired by the supplied reference ---
st.markdown(r'''<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
:root{--bg:#080909;--panel:#151717;--panel2:#1b1e1e;--line:#2a2e2e;--muted:#9a a3a1;--white:#f4f5f3;--green:#9be564;--mint:#61d7b0}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
.stApp{background:#080909;color:#f4f5f3}
[data-testid="stHeader"]{background:rgba(8,9,9,.96)}
.block-container{max-width:1600px;padding:1.15rem 1.5rem 2rem}
section[data-testid="stSidebar"]{background:#101212;border-right:1px solid #282c2c}
section[data-testid="stSidebar"] .block-container{padding:1.4rem 1rem}
h1,h2,h3{font-family:'Manrope',sans-serif;letter-spacing:-.04em;color:#f6f7f5}
.muted{color:#9ca5a2;font-size:.83rem}
.brand{font-family:Manrope,sans-serif;font-size:1.12rem;font-weight:800;letter-spacing:-.04em;padding:.25rem 0 1.1rem}
.brand span{color:#a5e879}
.eyebrow{font-size:.68rem;letter-spacing:.14em;text-transform:uppercase;color:#929b98;font-weight:700}
.panel{background:#151818;border:1px solid #292e2d;border-radius:17px;padding:16px 17px;margin-bottom:13px}
.panel-title{font-family:Manrope,sans-serif;font-weight:700;font-size:1rem;margin-bottom:5px}
.hero{border-radius:19px;overflow:hidden;min-height:255px;padding:23px;background:linear-gradient(90deg,rgba(0,0,0,.78),rgba(0,0,0,.05)),url('https://images.unsplash.com/photo-1518548419970-58e3b4079ab2?auto=format&fit=crop&w=1500&q=85') center 48%/cover;border:1px solid #333}
.hero h1{font-size:2rem;margin:.35rem 0 .4rem}.hero p{color:#d0d5d1;max-width:470px;font-size:.9rem}
.pill{display:inline-block;background:#252b28;border:1px solid #3c4941;color:#d6e9d5;border-radius:30px;padding:4px 9px;font-size:.68rem;margin:3px 4px 0 0}
.metric{font-family:Manrope,sans-serif;font-size:1.5rem;font-weight:800;letter-spacing:-.04em}
.metric-label{color:#a1aaa6;font-size:.73rem}
.trip-card{background:#151818;border:1px solid #292e2d;border-radius:16px;overflow:hidden;margin-bottom:10px}
.trip-card img{width:100%;height:125px;object-fit:cover;display:block}
.trip-card-body{padding:11px 13px}.trip-card-title{font-weight:700;font-size:.9rem}.trip-card-sub{font-size:.72rem;color:#a0aaa5;margin-top:3px}
.weather-day{background:#202424;border:1px solid #303636;border-radius:12px;padding:10px 5px;text-align:center;min-height:92px}
.weather-day b{font-size:.75rem}.weather-day div{font-size:1.25rem;margin:5px 0}.weather-day small{font-size:.67rem;color:#aab2ae}
.chat-bubble{background:#202525;border:1px solid #303837;border-radius:14px;padding:12px 14px;color:#e9eeea;font-size:.84rem;margin:6px 0}
.chat-user{background:#20382f;border-color:#315a49}
.stButton>button,.stDownloadButton>button{background:#e9f1e8;color:#101511;border:0;border-radius:999px;font-weight:700;padding:.55rem 1rem}
.stButton>button:hover,.stDownloadButton>button:hover{background:#b8ec91;color:#101511;border:0}
.stTextInput input,.stNumberInput input,.stSelectbox div[data-baseweb="select"],.stDateInput input,.stTextArea textarea{background:#202424!important;color:#f2f5f1!important;border:1px solid #343b39!important;border-radius:10px!important}
.stMultiSelect div[data-baseweb="select"]{background:#202424!important;border-radius:10px}
label{color:#cbd2ce!important;font-size:.78rem!important}
hr{border-color:#2a302e}
[data-testid="stMetric"]{background:#151818;border:1px solid #292e2d;padding:13px;border-radius:14px}
[data-testid="stMetricLabel"]{color:#a4ada8}
[data-testid="stMetricValue"]{color:#f4f6f2}
div[data-testid="stForm"]{background:#151818;border:1px solid #292e2d;border-radius:15px;padding:15px}
footer{visibility:hidden}
</style>''', unsafe_allow_html=True)


def wiki_destination_info(place):
    try:
        r=requests.get('https://en.wikipedia.org/w/api.php',params={'action':'query','list':'search','srsearch':place,'format':'json','srlimit':5},headers={'User-Agent':'StudentTravelPlanner/1.0'},timeout=6)
        r.raise_for_status(); results=r.json().get('query',{}).get('search',[])
        if not results:return None
        target=place.lower(); chosen=next((x for x in results if target in x.get('title','').lower()),results[0]); title=chosen['title']
        s=requests.get('https://en.wikipedia.org/api/rest_v1/page/summary/'+quote(title.replace(' ','_')),headers={'User-Agent':'StudentTravelPlanner/1.0'},timeout=6)
        if s.ok:
            d=s.json();return {'title':title,'description':d.get('extract',''),'url':d.get('content_urls',{}).get('desktop',{}).get('page','')}
    except Exception: pass
    return None

def money(n,c):return f'{c}{n:,.0f}'
def build_itinerary(place,days,budget,currency,interests,style,travellers,start):
    shares={'Budget':(.35,.30,.25,.10),'Standard':(.40,.30,.20,.10),'Comfort':(.45,.25,.20,.10),'Luxury':(.50,.20,.20,.10)}[style]
    labels=['Accommodation','Food','Local transport','Activities & buffer']; amounts=[budget*x for x in shares]
    info=wiki_destination_info(place); daily=budget/days
    lines=[f'# {days}-day travel plan: {place}',f'**Start date:** {start:%d %B %Y}  ',f'**Travellers:** {travellers}  ',f'**Total estimated budget:** {money(budget,currency)}  ',f'**Per person:** {money(budget/travellers,currency)}  ',f'**Travel style:** {style}  ',f'**Interests:** {", ".join(interests) if interests else "General sightseeing"}']
    lines += ['', '## Destination overview', info['description'] if info and info.get('description') else f'A flexible starter plan for {place}. Confirm local attractions, opening times and travel requirements before departure.']
    if info and info.get('url'):lines.append(f'[Destination reference]({info["url"]})')
    lines += ['', '## Estimated budget split','| Category | Estimate |','|---|---:|']
    lines += [f'| {a} | {money(b,currency)} |' for a,b in zip(labels,amounts)]
    lines += [f'| **Total** | **{money(budget,currency)}** |','','## Suggested itinerary']
    plans=[('Arrival & first impressions','Arrive, settle in, explore the nearby area and enjoy a relaxed local meal.'),('Landmarks & highlights','Choose key attractions that match your interests; group nearby stops together.'),('Culture & local food','Explore markets, neighbourhoods, museums or cultural experiences.'),('Nature & experiences','Plan a beach, park, viewpoint, hike or activity suited to the destination.'),('Flexible exploration','Use this day for a nearby attraction or anything missed earlier.'),('Slow travel','Keep the schedule light and enjoy local food and relaxed sightseeing.'),('Optional day trip','Consider a nearby town or attraction if the journey fits your budget.'),('Leisure & shopping','Explore at your own pace and leave room for souvenirs.'),('Personal favourites','Revisit a favourite area or add an experience you have not tried.'),('Departure','Check out, allow time for transfers and keep an emergency buffer.')]
    for i in range(days):
        t,d=plans[min(i,len(plans)-1)];lines += [f'### Day {i+1}: {t}',d,f'- Suggested group spend: around {money(daily,currency)}.']
    lines += ['','## Practical reminders','- Confirm prices, opening hours and availability directly before booking.','- Keep 5–10% aside for unexpected expenses.','- Compare accommodation and transport options.','- Check weather, local rules and travel advisories.','','> Estimates only: this demo does not provide live prices, verified availability or booking services.']
    return '\n\n'.join(lines),info

if 'messages' not in st.session_state:
    st.session_state.messages=[{'role':'assistant','content':'Hi! I’m your travel co-pilot. Tell me where you want to go, your dates and your budget — I’ll help shape the trip.'}]
if 'itinerary' not in st.session_state:st.session_state.itinerary=None
if 'destination' not in st.session_state:st.session_state.destination='Komodo Island, Indonesia'

# Sidebar
with st.sidebar:
    st.markdown('<div class="brand">✦ EDGE <span>TRAVEL</span></div>',unsafe_allow_html=True)
    st.markdown('<div class="eyebrow">WORKSPACE</div>',unsafe_allow_html=True)
    st.markdown('**▣  Trip dashboard**')
    st.markdown('☷  My itineraries')
    st.markdown('⌖  Explore destinations')
    st.markdown('▤  Budget planner')
    st.markdown('⚙  Settings')
    st.divider()
    st.markdown('<div class="eyebrow">SAVED PLANS</div>',unsafe_allow_html=True)
    st.markdown('''<div class="trip-card"><img src="https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=600&q=80"><div class="trip-card-body"><div class="trip-card-title">Island escape</div><div class="trip-card-sub">Beach • 5 days • Draft</div></div></div>
    <div class="trip-card"><img src="https://images.unsplash.com/photo-1516483638261-f4dbaf036963?auto=format&fit=crop&w=600&q=80"><div class="trip-card-body"><div class="trip-card-title">Coastal discovery</div><div class="trip-card-sub">Culture • 4 days • Saved</div></div></div>''',unsafe_allow_html=True)
    st.caption('Student project • Demo workspace')

# Header row
h1,h2=st.columns([3,1])
with h1:st.markdown('<div class="eyebrow">YOUR NEXT ADVENTURE STARTS HERE</div><h2 style="margin:.15rem 0 .2rem">Travel, thoughtfully planned.</h2><div class="muted">One workspace for destinations, budgets and trip ideas.</div>',unsafe_allow_html=True)
with h2:
    st.markdown('<div style="text-align:right;padding-top:10px;color:#aeb7b1;font-size:.8rem">●  Planner ready &nbsp;　◉　 ⋯</div>',unsafe_allow_html=True)

# Hero
st.markdown(f'''<div class="hero"><div class="eyebrow">FEATURED DESTINATION</div><h1>Find your kind of paradise.</h1><p>Build a trip that fits your pace, your interests and your budget. Start with a destination or let your ideas take shape here.</p><span class="pill">✦ Personalised planning</span><span class="pill">⌖ Flexible destinations</span><span class="pill">◷ Budget-aware</span></div>''',unsafe_allow_html=True)

# Quick metrics
m1,m2,m3,m4=st.columns(4)
for col,val,label in [(m1,'Any place','Destination'),(m2,'1–30 days','Trip length'),(m3,'Your budget','Spending plan'),(m4,'Custom','Travel style')]:
    with col:st.markdown(f'<div class="panel"><div class="metric">{val}</div><div class="metric-label">{label}</div></div>',unsafe_allow_html=True)

left,mid,right=st.columns([1.22,1.25,1],gap='medium')
with left:
    st.markdown('<div class="panel-title">✦ Build your trip</div><div class="muted">Tell us the essentials to create a starter itinerary.</div>',unsafe_allow_html=True)
    with st.form('planner_form'):
        place=st.text_input('Destination',value=st.session_state.destination,placeholder='City, region or country')
        a,b=st.columns(2)
        with a:days=st.number_input('Days',1,30,4)
        with b:travellers=st.number_input('Travellers',1,20,2)
        a,b=st.columns(2)
        with a:style=st.selectbox('Travel style',['Budget','Standard','Comfort','Luxury'],index=1)
        with b:currency_label=st.selectbox('Currency',['INR ₹','USD $','EUR €','GBP £','AED د.إ'])
        currency={'INR ₹':'₹','USD $':'$','EUR €':'€','GBP £':'£','AED د.إ':'د.إ'}[currency_label]
        budget=st.number_input('Total group budget',min_value=1,value=60000,step=1000)
        interests=st.multiselect('Interests',['Nature','Adventure','History & culture','Food','Shopping','Beaches','Nightlife','Family','Relaxation'],default=['Nature','Food'])
        start=st.date_input('Start date',value=date.today()+timedelta(days=30))
        submitted=st.form_submit_button('✦  Create my travel plan',use_container_width=True)
    if submitted:
        if not place.strip():st.error('Enter a destination to continue.')
        else:
            with st.spinner('Putting your trip together…'):
                itinerary,info=build_itinerary(place.strip(),int(days),float(budget),currency,interests,style,int(travellers),start)
            st.session_state.itinerary=itinerary;st.session_state.destination=place.strip()
            st.session_state.messages.append({'role':'assistant','content':f'Your starter plan for **{place.strip()}** is ready. Open the itinerary below to review it.'})
            st.rerun()

with mid:
    st.markdown('<div class="panel-title">⌖ Destination inspiration</div><div class="muted">A few places to spark your next journey.</div>',unsafe_allow_html=True)
    cards=[('Tropical coast','https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=900&q=85','Beaches • Slow travel'),('Mountain escape','https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=900&q=85','Nature • Adventure'),('Island discovery','https://images.unsplash.com/photo-1518548419970-58e3b4079ab2?auto=format&fit=crop&w=900&q=85','Water • Exploration')]
    for title,url,sub in cards:
        st.markdown(f'<div class="trip-card"><img src="{url}"><div class="trip-card-body"><div class="trip-card-title">{title}</div><div class="trip-card-sub">{sub}</div></div></div>',unsafe_allow_html=True)

with right:
    st.markdown('<div class="panel-title">☼ Weather preview</div><div class="muted">Illustrative sample only — not a live forecast.</div>',unsafe_allow_html=True)
    wcols=st.columns(3)
    for c,day,ico,temp in zip(wcols,['Today','Tue','Wed'],['☀️','⛅','🌦️'],['28°','27°','26°']):
        with c:st.markdown(f'<div class="weather-day"><b>{day}</b><div>{ico}</div><small>{temp}</small></div>',unsafe_allow_html=True)
    st.markdown('<div style="height:12px"></div><div class="panel-title">◫ Trip essentials</div>',unsafe_allow_html=True)
    for item in ['Travel documents','Clothing & essentials','Bookings to confirm','Local transport plan']:
        st.checkbox(item,key='check_'+item)
    st.markdown('<div class="muted">Tick items as you prepare. Always verify visa and entry rules from official sources.</div>',unsafe_allow_html=True)

# Map / chat row
st.divider()
mapcol,chatcol=st.columns([1,1.4],gap='large')
with mapcol:
    st.markdown('<div class="panel-title">⌖ Explore on the map</div>',unsafe_allow_html=True)
    st.markdown('<div class="muted">Open a live map search for your selected destination.</div>',unsafe_allow_html=True)
    st.markdown(f'''<div class="panel" style="min-height:170px;background:radial-gradient(circle at 25% 30%,#29483f,#182522 45%,#121817);display:flex;flex-direction:column;justify-content:center"><div style="font-size:2rem">🌍</div><div style="font-weight:700;font-size:1.05rem">{st.session_state.destination}</div><div class="muted">Map search opens in a new tab</div></div>''',unsafe_allow_html=True)
    st.link_button('Open destination map ↗','https://www.google.com/maps/search/?api=1&query='+quote(st.session_state.destination),use_container_width=True)
with chatcol:
    st.markdown('<div class="panel-title">✧ Your travel co-pilot</div><div class="muted">Ask about budgets, planning ideas or how to use this workspace.</div>',unsafe_allow_html=True)
    with st.container(height=220,border=True):
        for msg in st.session_state.messages:
            cls='chat-user' if msg['role']=='user' else ''
            who='You' if msg['role']=='user' else 'Travel co-pilot'
            st.markdown(f'<div class="chat-bubble {cls}"><b>{who}</b><br>{msg["content"]}</div>',unsafe_allow_html=True)
    prompt=st.chat_input('Ask your travel co-pilot…')
    if prompt:
        st.session_state.messages.append({'role':'user','content':prompt})
        low=prompt.lower()
        if any(x in low for x in ['budget','cost','price','cheap']):answer='Set your total group budget in **Build your trip**. I divide it into accommodation, food, local transport and activities. These are planning estimates, not live prices.'
        elif any(x in low for x in ['weather','forecast']):answer='The weather tiles are illustrative placeholders, not a live forecast. Check a trusted weather service for your destination and dates.'
        elif any(x in low for x in ['map','location','where']):answer='Use **Open destination map** to see a live map search for the destination currently selected in your trip planner.'
        elif any(x in low for x in ['hello','hi','hey']):answer='Hello! Tell me your destination, travel dates and budget. You can create a detailed starter itinerary using the trip builder.'
        else:answer='I can help organise your trip, suggest a budget split and create a day-by-day starter itinerary. Fill in **Build your trip** and select **Create my travel plan**.'
        st.session_state.messages.append({'role':'assistant','content':answer});st.rerun()
    if st.button('Clear conversation',key='clear_chat'):
        st.session_state.messages=[{'role':'assistant','content':'Hi! I’m your travel co-pilot. Where would you like to go?'}];st.rerun()

if st.session_state.itinerary:
    st.divider();st.markdown('<div class="panel-title">▤ Your personalised itinerary</div>',unsafe_allow_html=True)
    st.markdown(st.session_state.itinerary)
    st.download_button('⬇ Download itinerary',st.session_state.itinerary,'my_travel_itinerary.md','text/markdown')

st.divider()
st.caption('AI Travel Planner Chatbot • Academic demonstration. Destination overview uses optional Wikipedia lookup. Weather tiles are illustrative; map search opens Google Maps. No live booking, hotel availability or verified live prices.')
