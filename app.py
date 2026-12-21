import os
import json
import logging
from functools import lru_cache
from datetime import date, timedelta

import ee
import folium
import pandas as pd
import streamlit as st
from folium.plugins import Draw
from streamlit_folium import st_folium
from supabase import create_client, Client

# ─────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Agri-Scan Rwanda",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# CONSTANTS & PATHS
# ─────────────────────────────────────────────────────────────────────────────
def _secret(name: str) -> str | None:
    """Read a secret from Streamlit secrets or the environment. No defaults:
    credentials must never be hard-coded in this public repository."""
    try:
        value = st.secrets.get(name)
    except Exception:
        value = None
    return value or os.environ.get(name) or None


SUPABASE_URL = _secret("SUPABASE_URL")
SUPABASE_KEY = _secret("SUPABASE_KEY")
EE_PROJECT   = _secret("EE_PROJECT")

DISTRICT_SECTORS: dict[str, list[str]] = {
    "Bugesera": ["Gashora", "Juru", "Kamabuye", "Mareba", "Mayange", "Musenyi", "Mwogo", "Ngeruka", "Ntarama", "Nyamata", "Nyarugenge", "Rilima", "Ruhuha", "Rweru", "Shyara"],
    "Burera": ["Bungwe", "Butaro", "Cyanika", "Cyeru", "Gahunga", "Gatebe", "Gitovu", "Kagogo", "Kinoni", "Kinyababa", "Kivuye", "Nemba", "Rugengabari", "Ruhunde", "Rusarabuye", "Rwerere"],
    "Gakenke": ["Busengo", "Coko", "Cyabingo", "Gakenke", "Gashenyi", "Janja", "Kamubuga", "Karambo", "Kivuruga", "Mataba", "Minazi", "Mugunga", "Muhondo", "Muyongwe", "Muzo", "Ruli", "Rusasa", "Rushashi"],
    "Gasabo": ["Bumbogo", "Gatsata", "Gikomero", "Gisozi", "Jabana", "Jali", "Kacyiru", "Kimihurura", "Kimironko", "Kinyinya", "Ndera", "Nduba", "Rusororo", "Rutunga"],
    "Gatsibo": ["Gasange", "Gatsibo", "Gitoki", "Kabarore", "Kageyo", "Kiramuruzi", "Kiziguro", "Muhura", "Murambi", "Ngarama", "Nyagihanga", "Rugarama", "Rwimbogo"],
    "Gicumbi": ["Bukure", "Bwisige", "Byumba", "Cyumba", "Giti", "Kaniga", "Manyagiro", "Miyove", "Muko", "Mutete", "Nyamiyaga", "Nyankenke", "Rubaya", "Rushaki", "Rutare", "Ruvune", "Rwamiko", "Shangasha"],
    "Gisagara": ["Gikonko", "Gishubi", "Kansi", "Kigembe", "Mamba", "Mugombwa", "Mukindo", "Ndora", "Nyanza", "Save"],
    "Huye": ["Gishamvu", "Huye", "Kigoma", "Maraba", "Ruhashya", "Rusatira", "Rwaniro", "Simbi"],
    "Kamonyi": ["Gacurabwenge", "Kayenzi", "Kayumbu", "Mugina", "Musambira", "Ngamba", "Nyarubaka", "Rugarika", "Rukoma", "Runda"],
    "Karongi": ["Bwishyura", "Gashari", "Gishyita", "Gitesi", "Mubuga", "Mutuntu", "Rubengera", "Rugabano", "Ruganda", "Rwankuba", "Twumba"],
    "Kayonza": ["Gahini", "Kabare", "Kabarondo", "Mukarange", "Murundi", "Mwiri", "Ndego", "Nyamirama", "Rukara", "Ruramira", "Rwinkwavu"],
    "Kicukiro": ["Gahanga", "Gatenga", "Gikondo", "Kagarama", "Kanombe", "Kicukiro", "Masaka", "Niboye", "Nyarugunga"],
    "Kirehe": ["Gahara", "Gatore", "Kigarama", "Kigina", "Kirehe", "Mahama", "Mpanga", "Musaza", "Mushikiri", "Nasho", "Nyamugari", "Nyarubuye"],
    "Muhanga": ["Cyeza", "Kabacuzi", "Kibangu", "Kiyumba", "Muhanga", "Mushishiro", "Nyabinoni", "Nyamabuye", "Nyarusange", "Rongi", "Rugendabari", "Shyogwe"],
    "Musanze": ["Busogo", "Cyuve", "Gacaca", "Gashaki", "Gataraga", "Kimonyi", "Kinigi", "Muhoza", "Musanze", "Nkotsi", "Nyange", "Rwaza", "Shingiro"],
    "Ngoma": ["Gashanda", "Jarama", "Karembo", "Kazo", "Kibungo", "Mugesera", "Murama", "Mutenderi", "Remera", "Rukira", "Rukumberi", "Rurenge", "Sake", "Zaza"],
    "Ngororero": ["Bwira", "Gatumba", "Hindiro", "Kabaya", "Kavumu", "Matyazo", "Muhanda", "Muhororo", "Ndaro", "Ngororero", "Sovu"],
    "Nyabihu": ["Bigogwe", "Jenda", "Jomba", "Kabatwa", "Karago", "Kintobo", "Mukamira", "Muringa", "Rambura", "Rugera", "Rurembo", "Shyira"],
    "Nyagatare": ["Gatunda", "Karama", "Karangazi", "Katabagemu", "Kiyombe", "Matimba", "Mimuri", "Mukama", "Musheri", "Nyagatare", "Rukomo", "Rwempasha", "Rwimiyaga", "Tabagwe"],
    "Nyamagabe": ["Buruhukiro", "Gasaka", "Gatare", "Kaduha", "Kamegeri", "Kibirizi", "Kibumbwe", "Kitabi", "Mbazi", "Mugano", "Musange", "Musebeya", "Mushubi", "Nkomane", "Tare", "Uwinkingi"],
    "Nyamasheke": ["Bushekeri", "Bushenge", "Cyato", "Gihombo", "Kagano", "Kanjongo", "Karambi", "Karengera", "Kirimbi", "Macuba", "Mahembe", "Nyabitekeri", "Rangiro", "Ruharambuga", "Shangi"],
    "Nyanza": ["Busoro", "Cyabakamyi", "Kibilizi", "Mukingo", "Muyira", "Ntyazo", "Rwabicuma"],
    "Nyarugenge": ["Gitega", "Kanyinya", "Kigali", "Kimisagara", "Mageregere", "Muhima", "Nyakabanda", "Nyamirambo", "Rwezamenyo"],
    "Nyaruguru": ["Busanze", "Cyahinda", "Kibeho", "Kivu", "Mata", "Munini", "Ngera", "Nyabimata", "Nyagisozi", "Ruheru", "Ruramba", "Rusenge"],
    "Rubavu": ["Bugeshi", "Busasamana", "Cyanzarwe", "Gisenyi", "Kanama", "Kanzenze", "Mudende", "Nyakiriba", "Nyamyumba", "Nyundo", "Rubavu", "Rugerero"],
    "Ruhango": ["Bweramana", "Byimana", "Kabagali", "Kinazi", "Mbuye", "Mwendo", "Ntongwe"],
    "Rulindo": ["Base", "Burega", "Bushoki", "Buyoga", "Cyinzuzi", "Cyungo", "Kinihira", "Kisaro", "Masoro", "Mbogo", "Ngoma", "Ntarabana", "Rukozo", "Rusiga", "Shyrongi", "Tumba"],
    "Rusizi": ["Bugarama", "Butare", "Bweyeye", "Gashonga", "Giheke", "Gihundwe", "Gikundamvura", "Gitambi", "Kamembe", "Muganza", "Mururu", "Nkanka", "Nkombo", "Nkungu", "Nyakabuye", "Nyakarenzo", "Nzahaha"],
    "Rutsiro": ["Boneza", "Gihango", "Kigeyo", "Kivumu", "Manihira", "Mukura", "Murunda", "Musasa", "Mushonyi", "Mushubati", "Nyabirasi", "Ruhango", "Rusebeya"],
    "Rwamagana": ["Fumbwe", "Gahengeri", "Gishali", "Karenge", "Kigabiro", "Muhazi", "Munyaga", "Munyiginya", "Musha", "Muyumbu", "Mwulire", "Nyakaliro", "Nzige", "Rubona"],
}

# Cells per sector — pre-filtered so dropdown only shows cells
# belonging to the selected sector (prevents wrong-district crashes)
SECTOR_CELLS: dict[str, list[str]] = {
    "Base": ["Cyohoha", "Gitare", "Rwamahwa"],
    "Bigogwe": ["Arusha", "Kijote", "Kora", "Muhe"],
    "Boneza": ["Kabihogo", "Nkira"],
    "Bugarama": ["Pera", "Ryankana"],
    "Bugeshi": ["Buringo", "Butaka", "Hehu", "Kabumba", "Mutovu", "Nsherima", "Rusiza"],
    "Bukure": ["Kivumu"],
    "Bumbogo": ["Musave", "Nkuzuzu"],
    "Bungwe": ["Bungwe", "Bushenya", "Mudugari", "Tumba"],
    "Burega": ["Butangampundu", "Karengeri"],
    "Buruhukiro": ["Bushigishigi", "Gifurwe", "Kizimyamuriro", "Rambya"],
    "Busanze": ["Kirarangombe", "Nkanda", "Runyombyi", "Shororo"],
    "Busasamana": ["Gihonga", "Makoro", "Nyacyonga", "Rusura"],
    "Busengo": ["Birambo", "Butereri", "Byibuhiro", "Kamina", "Kirabo", "Mwumba"],
    "Bushekeri": ["Buvungira", "Mpumbu"],
    "Bushenge": ["Gasheke", "Impala", "Kagatamu", "Karusimbi"],
    "Bushoki": ["Giko", "Mukoto", "Nyirangarama"],
    "Busogo": ["Gisesero", "Sahara"],
    "Busoro": ["Kimirama", "Rukingiro", "Shyira"],
    "Butare": ["Butanda", "Gatereri", "Nyamihanda"],
    "Butaro": ["Muhotora", "Nyamicucu", "Rusumo"],
    "Buyoga": ["Gahororo", "Gitumba", "Ndarage"],
    "Bweramana": ["Buhanda", "Gitisi", "Rwinyana"],
    "Bweyeye": ["Gikungu", "Kiyabo", "Nyamuzi", "Rasano"],
    "Bwira": ["Cyahafi", "Gashubi", "Kabarondo", "Ruhindage"],
    "Bwishyura": ["Gitarama", "Kibuye", "Kiniha", "Nyarusazi"],
    "Bwisige": ["Bwisige", "Gihuke", "Mukono", "Nyabushingitwa"],
    "Byimana": ["Kamusenyi", "Kirengeri", "Mahembe", "Mpanda", "Ntenyo", "Nyakabuye"],
    "Byumba": ["Gacurabwenge", "Gisuna", "Kibali", "Kivugiza", "Ngondore", "Nyamabuye", "Nyarutarama"],
    "Coko": ["Kiruku", "Mbirima", "Nyanza"],
    "Cyabakamyi": ["Kadaho", "Nyabinyenga"],
    "Cyabingo": ["Muhaza", "Muhororo", "Muramba", "Mutanda"],
    "Cyahinda": ["Coko", "Cyahinda", "Gasasa", "Muhambara", "Rutobwe"],
    "Cyanika": ["Gasiza", "Gisovu", "Kabyiniro", "Kagitega", "Kamanyana"],
    "Cyanzarwe": ["Busigari", "Cyanzarwe", "Gora", "Kinyanzovu", "Makurizo", "Rwangara", "Rwanzekuma", "Ryabizige"],
    "Cyato": ["Bisumo"],
    "Cyeru": ["Ndongozi", "Ruyange"],
    "Cyeza": ["Biringaga", "Makera", "Shori"],
    "Cyinzuzi": ["Budakiranya", "Migendezo", "Rudogo"],
    "Cyumba": ["Gasunzu", "Muhambo", "Nyambare", "Nyaruka", "Rwankonjo"],
    "Cyungo": ["Burehe", "Rwili"],
    "Cyuve": ["Bukinanyana", "Buruba", "Migeshi", "Rwebeya"],
    "Fumbwe": ["Mununu", "Nyagasambu", "Nyakagunga", "Sasabirago"],
    "Gacaca": ["Gakoro", "Gasakuza", "Kabirizi", "Karwasa"],
    "Gacurabwenge": ["Kigembe", "Nkingo"],
    "Gahanga": ["Gahanga", "Karembure", "Murinja", "Nunga", "Rwabutenge"],
    "Gahara": ["Butezi", "Muhamba", "Murehe", "Nyagasenyi", "Nyakagezi", "Rubimba"],
    "Gahengeri": ["Gihumuza", "Kagezi", "Mutamwa", "Runyinya", "Rweri"],
    "Gahini": ["Juru", "Kahi", "Kiyenzi", "Urugarama"],
    "Gahunga": ["Gisizi", "Kidakama", "Nyangwe"],
    "Gakenke": ["Buheta", "Kagoma", "Rusagara"],
    "Gasaka": ["Kigeme", "Ngiryi", "Nyabivumu", "Nzega"],
    "Gasange": ["Kimana", "Teme", "Viro"],
    "Gashaki": ["Mbwe", "Muharuro"],
    "Gashanda": ["Cyerwa", "Giseri", "Munege", "Mutsindo"],
    "Gashari": ["Tongati"],
    "Gashenyi": ["Nyacyina", "Rukura"],
    "Gashonga": ["Birembo", "Buhokoro", "Kabakobwa", "Kacyuma", "Kamurehe", "Karemereye", "Muti", "Rusayo"],
    "Gashora": ["Kagomasi", "Ramiro"],
    "Gataraga": ["Gasizi", "Mudakama", "Murago", "Rubindi", "Rungu"],
    "Gatare": ["Bakopfu", "Mukongoro"],
    "Gatebe": ["Gabiro", "Musenda", "Rwambogo", "Rwasa"],
    "Gatenga": [],
    "Gatore": ["Curazo", "Cyunuzi", "Muganza", "Nyamiryango", "Rwabutazi", "Rwantonde"],
    "Gatsata": ["Karuruma"],
    "Gatsibo": ["Gatsibo", "Manishya", "Mugera", "Nyabicwamba", "Nyagahanga"],
    "Gatumba": ["Cyome", "Kamasiga"],
    "Gatunda": ["Cyagaju", "Nyamikamba", "Nyamirembe", "Nyangara", "Nyarurema", "Rwensheke"],
    "Gihango": ["Bugina", "Congo-nil", "Ruhingo", "Shyembe", "Teba"],
    "Giheke": ["Cyendajuru", "Gakomeye", "Giheke", "Ntura", "Rwega", "Shagasha", "Turambi"],
    "Gihombo": ["Gitwa"],
    "Gihundwe": ["Burunga", "Gatsiro", "Kagara", "Kamatita"],
    "Gikomero": ["Gicaca", "Kibara"],
    "Gikondo": [],
    "Gikonko": ["Cyiri", "Gikonko"],
    "Gikundamvura": ["Kizura", "Mpinga", "Nyamigina"],
    "Gisenyi": ["Amahoro", "Bugoyi", "Mbugangari", "Nengo", "Rubavu", "Umuganda"],
    "Gishali": ["Bwinsanga", "Cyinyana", "Gati", "Kavumu", "Ruhimbi", "Ruhunda"],
    "Gishamvu": ["Nyakibanda", "Nyumba"],
    "Gishubi": ["Nyakibungo", "Nyeranzi"],
    "Gishyita": ["Buhoro"],
    "Gisozi": [],
    "Gitambi": ["Cyingwa", "Gahungeri", "Hangabashi", "Mashesha"],
    "Gitega": ["Akabahizi", "Akabeza", "Gacyamo", "Kinyange"],
    "Gitesi": ["Kanunga", "Kirambo", "Nyamiringa", "Rwariro"],
    "Giti": ["Gatobotobo", "Tanda"],
    "Gitoki": ["Bukomane", "Cyabusheshe", "Karubungo", "Mpondwa", "Rubira"],
    "Gitovu": ["Mariba", "Runoga"],
    "Hindiro": ["Gatega", "Kajinge", "Marantima"],
    "Huye": ["Muyogoro", "Rukira"],
    "Jabana": ["Akamatamu", "Kidashya"],
    "Jali": ["Agateko", "Buhiza", "Nkusi", "Nyabuliba", "Nyamitanga"],
    "Janja": ["Gakindo", "Gashyamba", "Gatwa", "Karukungu"],
    "Jarama": ["Ihanika", "Jarama", "Kibimba", "Kigoma"],
    "Jenda": ["Kareba", "Nyirakigugu", "Rega"],
    "Jomba": ["Gasura", "Nyamitanzi"],
    "Juru": ["Kabukuba", "Mugorore", "Musovu", "Rwinume"],
    "Kabacuzi": ["Kibyimba", "Sholi"],
    "Kabagali": [],
    "Kabare": ["Cyarubare", "Gitara", "Rubumba"],
    "Kabarondo": ["Cyabajwa", "Cyinzovu", "Kabura", "Rusera"],
    "Kabarore": ["Kabarore", "Kabeza", "Marimba", "Nyabikiri", "Simbwa"],
    "Kabatwa": ["Basumba", "Batikoti", "Cyamvumba", "Gihorwe", "Myuga", "Ngando"],
    "Kabaya": ["Busunzu", "Nyenyeri"],
    "Kacyiru": ["Kamatamu", "Kamutwa", "Kibaza"],
    "Kaduha": [],
    "Kagano": ["Mubumbano", "Ninzi", "Shara"],
    "Kagarama": ["Kanserege", "Rukatsa"],
    "Kageyo": ["Busetsa", "Gituza", "Kintu", "Nyagisozi"],
    "Kagogo": ["Kabaya", "Kayenzi", "Kiringa"],
    "Kamabuye": ["Biharagu", "Burenge", "Kampeka", "Nyakayaga", "Tunda"],
    "Kamegeri": ["Bwama", "Kamegeri", "Kizi", "Nyarusiza", "Rususa"],
    "Kamembe": ["Cyangugu", "Gihundwe", "Kamashangi", "Kamurera"],
    "Kamubuga": ["Kamubuga", "Kidomo", "Mbatabata", "Rukore"],
    "Kanama": ["Kamuhoza", "Mahoko", "Musabike", "Rusongati", "Yungwe"],
    "Kaniga": ["Bugomba", "Gatoma", "Mulindi", "Nyarwambu", "Rukurura"],
    "Kanjongo": ["Kibogora", "Kigoya", "Raro", "Susa"],
    "Kanombe": ["Busanza"],
    "Kansi": ["Akaboti", "Sabusaro"],
    "Kanyinya": ["Nyamweru", "Nzove"],
    "Kanzenze": ["Kanyirabigogo", "Kirerema", "Nyamikongi", "Nyamirango", "Nyaruteme"],
    "Karago": ["Cyamabuye", "Gatagara", "Gihirwa", "Kadahenda"],
    "Karama": ["Bushara", "Cyenkwanzi", "Gikagati", "Gikundamvura", "Ndego", "Nyakiga"],
    "Karambi": ["Gasovu", "Gitwe", "Rushyarara"],
    "Karambo": ["Kanyanza"],
    "Karangazi": ["Kamate", "Kizirakome", "Mbare", "Musenyi", "Ndama", "Nyagashanga", "Rubagabaga", "Rwenyemera", "Rwisirabo"],
    "Karembo": ["Akaziba", "Karaba", "Nyamirambo"],
    "Karenge": ["Bicaca", "Kabasore", "Kangamba", "Nyabubare"],
    "Karengera": ["Gasayo", "Gashashi", "Higiro", "Miko", "Mwezi"],
    "Katabagemu": ["Bayigaburire", "Kaduha", "Kanyeganyege", "Katabagemu", "Nyakigando", "Rugazi", "Rutoma"],
    "Kavumu": ["Murinzi", "Nyamugeyo", "Tetero"],
    "Kayenzi": ["Cubi"],
    "Kayumbu": [],
    "Kazo": ["Birenga", "Gahurire", "Karama", "Kinyonzo", "Umukamba"],
    "Kibangu": ["Gisharu", "Rubyiniro", "Ryakanimba"],
    "Kibeho": ["Kibeho", "Mbasa"],
    "Kibilizi": ["Mututu", "Rwotso"],
    "Kibirizi": ["Gashiha", "Ruhunga", "Uwindekezi"],
    "Kibumbwe": ["Gakanka", "Kibibi", "Nyakiza"],
    "Kibungo": ["Cyasemakamba", "Gahima", "Gatonde", "Karenge", "Mahango"],
    "Kicukiro": ["Kicukiro"],
    "Kigabiro": ["Sibagire", "Sovu"],
    "Kigali": ["Kigali", "Ruriba"],
    "Kigarama": ["Cyanya", "Kigarama", "Kiremera", "Nyakerera", "Nyankurazo"],
    "Kigembe": ["Agahabwa", "Impinga", "Nyabikenke"],
    "Kigeyo": ["Buhindure", "Nkora", "Nyagahinika", "Rukaragata"],
    "Kigina": ["Gatarama", "Ruhanga", "Rwanteru"],
    "Kigoma": ["Gishihe", "Kabatwa", "Musebeya"],
    "Kimihurura": ["Kamukina", "Kimihurura", "Rugando"],
    "Kimironko": ["Kibagabaga"],
    "Kimisagara": ["Katabaro", "Kimisagara"],
    "Kimonyi": ["Birira", "Buramira", "Mbizi"],
    "Kinazi": ["Burima", "Gisali", "Kinazi"],
    "Kinigi": ["Bisoke", "Kaguhu", "Kampanga", "Nyabigoma", "Nyonirima"],
    "Kinihira": ["Butunzi", "Karegamazi", "Marembo"],
    "Kinoni": ["Gafuka", "Nkenke", "Nkumba"],
    "Kintobo": ["Gatovu", "Kintobo", "Rukondo", "Ryinyo"],
    "Kinyababa": ["Kaganda", "Musasa", "Rutovu"],
    "Kinyinya": ["Gacuriro", "Kagugu"],
    "Kiramuruzi": ["Akabuga", "Gakenke", "Gakoni", "Nyabisindu"],
    "Kirehe": ["Gahama", "Kirehe", "Nyabigega", "Nyabikokora", "Rwesero"],
    "Kirimbi": ["Cyimpindu", "Karengera"],
    "Kisaro": ["Gitatsa", "Kamushenyi", "Sayo"],
    "Kitabi": ["Mujuga", "Mukungu", "Shaba", "Uwingugu"],
    "Kivu": ["Cyanyirankora", "Gahurizo", "Kimina", "Kivu"],
    "Kivumu": ["Bunyoni", "Bunyunju", "Kabere", "Kabujenje"],
    "Kivuruga": ["Cyintare", "Rugimbu", "Ruhinga", "Sereri"],
    "Kivuye": ["Bukwashuri", "Gashanje", "Murwa", "Nyirataba"],
    "Kiyombe": ["Gataba", "Gitenga", "Kabungo", "Karambo", "Karujumba", "Tovu"],
    "Kiyumba": ["Budende", "Ruhina", "Rukeri"],
    "Kiziguro": ["Agakomeye", "Mbogo", "Ndatemwa", "Rubona"],
    "Macuba": ["Mutongo", "Nyakabingo", "Vugangoma"],
    "Mageregere": ["Kankuba", "Ntungamo", "Nyarufunzo", "Nyarurenzi", "Runzenze"],
    "Mahama": ["Kamombo", "Mwoga", "Saruhembe", "Umunini"],
    "Mahembe": ["Gisoke", "Nyakavumu"],
    "Mamba": ["Kabumbwe", "Mamba", "Muyaga"],
    "Manihira": ["Haniro", "Muyira", "Tangabo"],
    "Manyagiro": ["Nyiragifumba", "Nyiravugiza", "Rusekera", "Ryaruyumba"],
    "Maraba": ["Buremera", "Gasumba", "Shanga"],
    "Mareba": ["Rango"],
    "Masaka": ["Ayabaraya", "Cyimo", "Mbabe", "Rusheshe"],
    "Masoro": ["Nyamyumba", "Shengampuli"],
    "Mata": ["Gorwe", "Ramba"],
    "Mataba": ["Buyange", "Gikombe"],
    "Matimba": ["Bwera", "Cyembogo", "Kagitumba", "Kanyonza", "Matimba", "Nyabwishongwezi", "Rwentanga"],
    "Matyazo": ["Binana", "Rwamiko"],
    "Mayange": ["Gakamba", "Kagenge", "Mbyo"],
    "Mbazi": ["Manwari", "Mutiwingoma", "Ngambi", "Ngara"],
    "Mbogo": ["Bukoro", "Mushari", "Ngiramazi"],
    "Mbuye": ["Cyanza", "Gisanga", "Kizibere", "Nyakarekare"],
    "Mimuri": ["Gakoma", "Mahoro", "Mimuri", "Rugari"],
    "Minazi": ["Gasiho"],
    "Miyove": ["Miyove"],
    "Mpanga": ["Bwiyorere", "Kankobwa", "Mpanga", "Mushongi", "Nasho", "Nyakabungo", "Rubaya"],
    "Mubuga": ["Kagabiro", "Murangara", "Ryaruhanga"],
    "Mudende": ["Bihungwe", "Kanyundo", "Micinyiro", "Mirindi", "Ndoranyi", "Rwanyakayaga"],
    "Mugano": ["Gitondorero", "Suti", "Yonde"],
    "Muganza": ["Cyarukara"],
    "Mugesera": ["Akabungo", "Mugatare", "Ntanga", "Nyamugari", "Nyange"],
    "Mugina": ["Jenda", "Kabugondo", "Mbati", "Mugina", "Nteko"],
    "Mugombwa": ["Baziro", "Kibayi", "Kibu", "Mugombwa", "Mukomacara"],
    "Mugunga": ["Munyana", "Mutego", "Nkomane", "Rutabo", "Rutenderi", "Rwamambe"],
    "Muhanda": ["Mashya", "Ngoma", "Rutagara"],
    "Muhanga": ["Kanyinya"],
    "Muhazi": ["Byeza", "Karitutu", "Kitazigurwa", "Nsinda", "Nyarusange"],
    "Muhima": ["Kabasengerezi", "Nyabugogo", "Rugenge", "Ubumwe"],
    "Muhondo": ["Busake", "Bwenda", "Huro", "Musagara", "Ruganda", "Rwinkuba"],
    "Muhororo": ["Bweramana", "Myiha", "Rugogwe", "Rusororo", "Sanza"],
    "Muhoza": ["Cyabararika", "Kigombe", "Mpenge", "Ruhengeri"],
    "Muhura": ["Bibare", "Gakorokombe", "Mamfu", "Rumuli", "Taba"],
    "Mukama": ["Bufunda", "Gatete", "Gihengeri", "Gishororo", "Kagina"],
    "Mukamira": ["Jaba", "Kanyove", "Rukoma", "Rurengeri"],
    "Mukarange": ["Bwiza", "Kayonza", "Mburabuturo", "Nyagatovu", "Rugendabari"],
    "Mukindo": ["Mukiza", "Nyabisagara"],
    "Mukingo": ["Cyerezo", "Kiruli", "Ngwa", "Nkomero"],
    "Muko": ["Cyamuhinda", "Mwendo", "Ngange"],
    "Mukura": ["Kagusa", "Rufungo"],
    "Munini": ["Giheta", "Ngarurira", "Ngeri", "Ntwali", "Nyarure"],
    "Munyaga": ["Nkungu", "Rweru", "Zinga"],
    "Munyiginya": ["Binunga", "Bwana", "Cyarukamba", "Cyimbazi", "Nkomangwa", "Nyarubuye"],
    "Murama": ["Gitaraga", "Kigabiro", "Mvumba", "Sakara"],
    "Murambi": ["Nyamiyaga", "Rwankuba", "Rwimitereri"],
    "Muringa": ["Mulinga", "Mwiyanike", "Nyamasheke", "Rwantobo"],
    "Murunda": ["Mburamazi", "Rugeyo", "Twabugezi"],
    "Murundi": ["Buhabwa", "Murundi", "Ryamanyoni"],
    "Mururu": ["Kabahinda", "Kabasigirira", "Tara"],
    "Musambira": ["Mpushi", "Rukambura"],
    "Musange": ["Masagara", "Masizi"],
    "Musanze": ["Cyabagarura", "Garuka", "Kabazungu"],
    "Musasa": [],
    "Musaza": ["Gasarabwayi", "Kabuga", "Mubuga", "Musaza", "Nganda"],
    "Musebeya": ["Nyarurambi", "Rugano", "Runege", "Sekera"],
    "Musenyi": ["Nyagihunika", "Rulindo"],
    "Musha": ["Akabare", "Budahanda", "Kagarama", "Musha", "Nyakabanda"],
    "Musheri": ["Kibirizi", "Kijojo", "Musheri", "Nyagatabire", "Nyamiyonga", "Rugarama i", "Rugarama ii"],
    "Mushikiri": ["Bisagara", "Cyamigurwa", "Rugarama", "Rwanyamuhanga", "Rwayikona"],
    "Mushishiro": ["Matyazo", "Munazi", "Nyagasozi", "Rwasare", "Rwigerero"],
    "Mushonyi": ["Biruyi", "Kaguriro", "Magaba", "Rurara"],
    "Mushubati": ["Cyarusera", "Mageragere", "Sure"],
    "Mushubi": ["Buteteri", "Cyobe", "Gashwati"],
    "Mutenderi": ["Karwema", "Mutenderi", "Muzingira"],
    "Mutete": ["Gaseke", "Mutandi"],
    "Mutuntu": ["Byogo", "Gisayura", "Kanyege", "Kinyonzwe", "Murengezo", "Rwufi"],
    "Muyira": ["Migina", "Nyamure"],
    "Muyongwe": ["Bumba", "Karyango", "Nganzo", "Va"],
    "Muyumbu": ["Akinyambo", "Bujyujyu", "Ntebe", "Nyarukombe"],
    "Muzo": ["Kabatezi", "Kiryamo", "Mwiyando", "Rwa"],
    "Mwendo": ["Gafunzo", "Gishweru", "Kamujisho", "Kubutare", "Mutara", "Nyabibugu", "Saruheshyi"],
    "Mwiri": ["Kageyo", "Migera", "Nyawera"],
    "Mwogo": ["Bitaba", "Rugunga"],
    "Mwulire": ["Bicumbi", "Bushenyi", "Mwulire", "Ntunga"],
    "Nasho": ["Cyambwe", "Kagese", "Ntaruka", "Rubirizi", "Rugoma"],
    "Ndaro": ["Bijyojyo", "Bitabage", "Kabageshi", "Kibanda", "Kinyovi"],
    "Ndego": ["Byimana", "Isangano", "Karambi", "Kiyovu"],
    "Ndera": ["Cyaruzinge", "Masoro", "Mukuyu", "Rudashya"],
    "Ndora": ["Bweya", "Cyamukuza", "Dahwe", "Gisagara", "Mukande"],
    "Nduba": ["Gasanze", "Gatunga", "Muremure", "Sha", "Shango"],
    "Nemba": ["Rushara"],
    "Ngamba": ["Kazirabonde"],
    "Ngarama": ["Bugamba", "Kigasha", "Ngarama", "Nyarubungo"],
    "Ngera": ["Mukuge"],
    "Ngeruka": ["Ngeruka", "Nyakayenzi"],
    "Ngoma": ["Mugote", "Munyarwanda"],
    "Ngororero": ["Kaseke", "Kazabe", "Mugano", "Torero"],
    "Niboye": ["Niboye"],
    "Nkanka": ["Kamanyenga", "Kangazi", "Kinyaga", "Rugabano"],
    "Nkomane": ["Bitandara", "Musaraba", "Mutengeri", "Nyarwungo", "Shyeru", "Twiya"],
    "Nkombo": ["Bigoga", "Bugarura", "Ishywa", "Kamagimbo", "Rwenje"],
    "Nkotsi": ["Bikara", "Gashinga", "Mubago", "Rugeshi", "Ruyumba"],
    "Nkungu": ["Kiziguro"],
    "Ntarabana": ["Kajevuba", "Kiyanza", "Mahaza"],
    "Ntarama": ["Cyugaro", "Kanzenze", "Kibungo"],
    "Ntongwe": ["Kebero", "Nyarurama"],
    "Ntyazo": ["Bugali", "Kagunga", "Katarara"],
    "Nyabimata": ["Gihemvu", "Mishungero", "Nyabimata"],
    "Nyabinoni": ["Gashorera", "Masangano", "Mbuga", "Muvumba", "Nyarusozi"],
    "Nyabirasi": ["Busuku"],
    "Nyabitekeri": ["Kinunga", "Muyange", "Ntango"],
    "Nyagatare": ["Barija", "Bushoga", "Cyabayaga", "Gakirage", "Kamagiri", "Nsheke", "Nyagatare", "Rutaraka", "Ryabega"],
    "Nyagihanga": ["Gitinda", "Kibare", "Mayange", "Murambi", "Nyagitabire", "Nyamirama"],
    "Nyagisozi": ["Maraba", "Mwoya", "Nkakwa"],
    "Nyakabanda": ["Kabuguru i", "Munanira i", "Munanira ii", "Nyakabanda i", "Nyakabanda ii"],
    "Nyakabuye": ["Gasebeya", "Kamanu", "Kiziho", "Mashyuza", "Nyabintare"],
    "Nyakaliro": ["Bihembe", "Gishore", "Rwimbogo"],
    "Nyakarenzo": ["Kabagina", "Kanoga", "Karangiro", "Rusambu", "Ryamuhirwa"],
    "Nyakiriba": ["Bisizi", "Kanyefurwe", "Nyarushyamba"],
    "Nyamabuye": ["Gahogo", "Gifumba"],
    "Nyamata": ["Kayumba", "Maranyundo", "Nyamata y' umujyi"],
    "Nyamirama": ["Gikaya", "Musumba", "Rurambi", "Shyogo"],
    "Nyamirambo": ["Mumena"],
    "Nyamiyaga": ["Gahumuliza", "Jamba", "Kiziba", "Mataba"],
    "Nyamugari": ["Bukora", "Kagasa", "Kazizi", "Kiyanzi"],
    "Nyamyumba": ["Burushya", "Kinigi", "Kiraga"],
    "Nyange": ["Cyivugiza", "Kamwumba", "Muhabura", "Ninda"],
    "Nyankenke": ["Butare", "Kigogo", "Kinishya", "Rusasa", "Rutete", "Rwagihura", "Yaramba"],
    "Nyanza": ["Nyaruteja", "Umubanga"],
    "Nyarubaka": ["Kambyeyi", "Kigusa", "Nyagishubi", "Ruyanza"],
    "Nyarubuye": ["Mareba", "Nyabitare", "Nyarutunga"],
    "Nyarugenge": ["Ngenda"],
    "Nyarugunga": ["Kamashashi", "Nonko"],
    "Nyarusange": ["Mbiriri", "Musongati", "Ngaru", "Rusovu"],
    "Nyundo": ["Bahimba", "Kavomo", "Mukondo", "Terimbere"],
    "Nzahaha": ["Butambamo", "Kigenge", "Murya", "Nyenji", "Rwinzuki"],
    "Nzige": ["Akanzu"],
    "Rambura": ["Guriro", "Kibisabo", "Mutaho", "Rugamba"],
    "Rangiro": ["Banda", "Jurwe"],
    "Remera": ["Bugera", "Ndekwe"],
    "Rilima": ["Karera", "Kimaranzara", "Ntarama", "Nyabagendwa"],
    "Rongi": ["Gasagara", "Ruhango"],
    "Rubavu": ["Buhaza", "Burinda", "Byahi", "Murara", "Rukoko"],
    "Rubaya": ["Gihanga", "Gishambashayo", "Gishari", "Muguramo"],
    "Rubengera": ["Bubazi", "Gacaca", "Gisanze", "Nyarugenge", "Ruragwe"],
    "Rubona": ["Byinza", "Kabatasi", "Kabuye", "Mabare", "Nawe"],
    "Rugabano": ["Mucyimba", "Rwungo"],
    "Ruganda": ["Biguhu", "Kabingo", "Kinyovu", "Nyabikeri", "Nyamugwagwa", "Rugobagoba"],
    "Rugarama": ["Bugarama", "Gihuta", "Kanyangese", "Matare", "Matunguru", "Remera"],
    "Rugarika": ["Kigese", "Masaka", "Sheli"],
    "Rugendabari": ["Gasave", "Kibaga", "Nsanga"],
    "Rugengabari": ["Kilibata", "Mucaca", "Nyanamo", "Rukandabyuma"],
    "Rugera": ["Marangara", "Nyagahondo", "Nyarutembe", "Tyazo"],
    "Rugerero": ["Basa", "Gisa", "Kabilizi", "Muhira", "Rushubi"],
    "Ruhango": ["Gihira", "Nyakarera", "Rugasa", "Rundoyi"],
    "Ruharambuga": ["Kanazi", "Ntendezi", "Save", "Wimana"],
    "Ruhashya": ["Busheshi", "Mara", "Ruhashya"],
    "Ruheru": ["Gitita", "Uwumusebeya"],
    "Ruhuha": ["Bihari", "Gatanga", "Kindama", "Ruhuha"],
    "Ruhunde": ["Gatare", "Gitovu"],
    "Rukara": ["Kawangire", "Rukara", "Rwimishinya"],
    "Rukira": ["Buliba", "Kibatsi", "Nyaruvumu", "Nyinya"],
    "Rukoma": ["Bugoba", "Buguri", "Gishyeshye", "Mwirute"],
    "Rukomo": ["Gahurura", "Gashenyi", "Nyakagarama", "Rukomo ii"],
    "Rukozo": ["Buraro", "Bwimo", "Mberuka", "Mbuye"],
    "Rukumberi": ["Ntovi", "Rubago", "Rwintashya"],
    "Ruli": ["Busoro", "Gikingo", "Jango", "Ruli"],
    "Runda": ["Gihara", "Kabagesera", "Ruyenzi"],
    "Ruramba": ["Giseke", "Nyarugano", "Ruramba"],
    "Ruramira": ["Bugambira", "Nkamba", "Ruyonza", "Umubuga"],
    "Rurembo": ["Gahondo", "Kirimbogo", "Mwana", "Rwaza"],
    "Rurenge": ["Akagarama", "Muhurire", "Musya", "Rugese", "Rujambara", "Rwikubo"],
    "Rusarabuye": ["Kabona", "Ndago"],
    "Rusasa": ["Kamonyi", "Nyundo", "Rumbi"],
    "Rusatira": ["Buhimba", "Kimirehe", "Kimuna", "Mugogwe"],
    "Rusebeya": ["Mberi", "Ruronde"],
    "Rusenge": ["Bunge", "Cyuna", "Gikunzi", "Raranzige", "Rusenge"],
    "Rushaki": ["Gitega", "Kamutora", "Karurama"],
    "Rushashi": ["Burimba", "Busanane", "Joma", "Raba", "Razi", "Shyombwe"],
    "Rusiga": ["Gako", "Kirenge"],
    "Rusororo": ["Bisenga", "Kabuga i", "Kabuga ii", "Kinyana", "Mbandazi"],
    "Rutare": ["Bikumba", "Gasharu", "Gatwaro", "Munanira", "Nkoto"],
    "Rutunga": ["Gasabo", "Indatemwa", "Kabaliza", "Kacyatwa", "Kibenga"],
    "Ruvune": ["Cyandaro", "Gasambya", "Gashirira", "Rebero", "Ruhondo"],
    "Rwabicuma": ["Gacu", "Gishike", "Mushirarungu", "Runga"],
    "Rwamiko": ["Cyeru", "Nyagahinga"],
    "Rwaniro": ["Kamwambi", "Kibiraro", "Nyaruhombo", "Shyunga"],
    "Rwankuba": ["Bigugu", "Bisesero", "Gasata", "Nyakamira", "Nyarusanga", "Rubazo"],
    "Rwaza": ["Bumara", "Kabushinge", "Musezero", "Nturo"],
    "Rwempasha": ["Cyenjonjo", "Gasinga", "Kabare", "Kazaza", "Mishenyi", "Rukorota", "Rutare", "Rwempasha", "Ryeru"],
    "Rwerere": ["Gacundura", "Gashoro", "Ruconsho"],
    "Rweru": ["Batima", "Kintambwe", "Mazane", "Nemba", "Nkanga", "Sharita"],
    "Rwezamenyo": ["Kabuguru ii", "Rwezamenyo i", "Rwezamenyo ii"],
    "Rwimbogo": ["Kiburara", "Munini", "Nyamatete", "Rwikiniro"],
    "Rwimiyaga": ["Gacundezi", "Kirebe", "Ntoma", "Nyarupfubire", "Nyendo", "Rutungu", "Rwimiyaga"],
    "Rwinkwavu": ["Gihinga", "Mbarara", "Mukoyoyo", "Nkondo"],
    "Sake": ["Kibonde"],
    "Save": ["Gatoki", "Rwanza", "Shyanda", "Zivu"],
    "Shangasha": ["Nyabishambi", "Shangasha"],
    "Shangi": ["Shangi"],
    "Shingiro": ["Gakingo", "Kibuguzo", "Mudende", "Mugari"],
    "Shyara": ["Kabagugu", "Kamabuye", "Nziranziza"],
    "Shyira": ["Cyimanzovu", "Kanyamitana", "Kintarure", "Shaki"],
    "Shyogwe": ["Kinini"],
    "Shyrongi": ["Bugaragara", "Kijabagwe", "Muvumu", "Rutonde"],
    "Simbi": ["Gisakura", "Kabusanza", "Mugobore", "Nyangazi"],
    "Sovu": ["Kagano", "Kanyana", "Nyabipfura"],
    "Tabagwe": ["Gishuro", "Gitengure", "Nkoma", "Nyabitekeri", "Nyagatoma", "Shonga", "Tabagwe"],
    "Tare": ["Gasarenda", "Kaganza", "Nkumbure"],
    "Tumba": ["Barari", "Gahabwa", "Misezero", "Nyirabirori"],
    "Twumba": ["Bihumbe", "Gakuta", "Gitabura", "Rutabi"],
    "Uwinkingi": ["Bigumira", "Gahira", "Kibyagira", "Mudasomwa", "Munyege"],
    "Zaza": ["Nyagatugunda", "Ruhembe"],
}

_SECTOR_GEOM_PATH = os.path.join(os.path.dirname(__file__), "rwanda_sectors.json")
_CELL_GEOM_PATH   = os.path.join(os.path.dirname(__file__), "rwanda_cells.json")

@lru_cache(maxsize=1)
def _load_sector_geometries() -> dict:
    try:
        with open(_SECTOR_GEOM_PATH) as f:
            return json.load(f)
    except FileNotFoundError:
        logger.warning("Sector geometry file not found: %s", _SECTOR_GEOM_PATH)
        return {}

@lru_cache(maxsize=1)
def _load_cell_geometries() -> dict:
    try:
        with open(_CELL_GEOM_PATH) as f:
            return json.load(f)
    except FileNotFoundError:
        logger.warning("Cell geometry file not found: %s", _CELL_GEOM_PATH)
        return {}

SEVERE_STRESS_ZSCORE = -1.0 
SOC_CONVERSION_FACTOR  = 10.0
MAX_CLOUD_PCT         = 30
WET_MONTHS            = {3, 4, 5, 10, 11, 12}
WORLDCOVER_CROPLAND    = 40

HIGH_ALERT_PCT     = 15.0
MODERATE_ALERT_PCT =  5.0

# ─────────────────────────────────────────────────────────────────────────────
# CACHED RESOURCES & HELPERS
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_resource(show_spinner=False)
def get_supabase() -> Client | None:
    if not SUPABASE_URL or not SUPABASE_KEY:
        logger.warning("Supabase not configured (SUPABASE_URL/SUPABASE_KEY missing); UPI lookup disabled.")
        return None
    try:
        return create_client(SUPABASE_URL, SUPABASE_KEY)
    except Exception as exc:
        logger.error("Supabase init failed: %s", exc)
        return None

@st.cache_resource(show_spinner=False)
def init_earth_engine() -> bool:
    try:
        if "gcp_service_account" in st.secrets:
            creds_dict = dict(st.secrets["gcp_service_account"])
            credentials = ee.ServiceAccountCredentials(
                creds_dict["client_email"], key_data=json.dumps(creds_dict)
            )
            ee.Initialize(credentials, project=EE_PROJECT or creds_dict.get("project_id"))
        elif "EE_PRIVATE_KEY_JSON" in st.secrets:
            key_json = st.secrets.get("EE_PRIVATE_KEY_JSON")
            key_data = json.loads(key_json)
            credentials = ee.ServiceAccountCredentials(
                key_data["client_email"], key_data=key_data
            )
            ee.Initialize(credentials, project=EE_PROJECT or key_data.get("project_id"))
        elif EE_PROJECT:
            ee.Initialize(project=EE_PROJECT)
        else:
            logger.error("EE_PROJECT secret/env var not configured.")
            return False
        _ = ee.Number(1).add(1).getInfo()
        return True
    except Exception as exc:
        logger.error("Earth Engine init failed: %s", exc)
        return False

def send_sms_alert(
    supabase_client,
    district: str,
    sector: str,
    stress_pct: float,
    stress_km2: float,
    season_label: str,
    alert_label: str,
) -> tuple[int, str]:
    """
    Fetch active contacts for the district/sector from Supabase
    and send an SMS alert via Africa's Talking Sandbox.
    Returns (number_sent, status_message).
    """
    try:
        at_username = _secret("AT_USERNAME")
        at_api_key = _secret("AT_API_KEY")
        sender_id   = _secret("AT_SENDER_ID") or "AgriScan"

        if not at_username or not at_api_key:
            return 0, "Africa's Talking not configured (AT_USERNAME/AT_API_KEY secrets missing). SMS alerts are disabled."

        # Fetch contacts for this district
        query = supabase_client.table("contacts").select("*").eq("district", district).eq("active", True)
        if sector and sector != "All Sectors":
            # Get sector-specific contacts OR district-wide contacts
            resp = supabase_client.table("contacts").select("*").eq("district", district).eq("active", True).execute()
        else:
            resp = query.execute()

        contacts = resp.data if resp.data else []
        if not contacts:
            return 0, f"No active contacts found for {district}."

        phones = [c["phone"] for c in contacts]

        # Build SMS message
        location = sector if (sector and sector != "All Sectors") else district
        msg = (
            f"AGRI-SCAN ALERT [{location}] {season_label}\n"
            f"{alert_label}: {stress_pct}% of cropland ({stress_km2} km2) under severe stress.\n"
            f"Immediate field inspection recommended.\n"
            f"- Agri-Scan Rwanda"
        )

        # Send via Africa's Talking Python SDK
        import africastalking as _at
        _at.initialize(at_username, at_api_key)
        response = _at.SMS.send(msg, phones)
        recipients = response.get("SMSMessageData", {}).get("Recipients", [])
        sent = len([r for r in recipients if r.get("status") == "Success"])
        return sent, f"✅ Alert sent to {sent} contact(s) in {location}."

    except Exception as exc:
        return 0, f"SMS error: {exc}"


def add_ee_layer(fmap: folium.Map, ee_image: ee.Image, vis_params: dict, name: str) -> None:
    map_id_dict = ee.Image(ee_image).getMapId(vis_params)
    folium.TileLayer(
        tiles=map_id_dict["tile_fetcher"].url_format,
        attr="Google Earth Engine",
        name=name,
        overlay=True,
        control=True,
    ).add_to(fmap)

def _lookup_geometry(geoms: dict, *names: str):
    """Try composite keys first (district|sector|cell), then plain name."""
    keys = []
    for sep in ("|", "/", " - ", "_"):
        keys.append(sep.join(names))
    keys.append(names[-1])
    for key in keys:
        if key in geoms:
            return geoms[key]
    return None


def build_roi(district: str, sector: str, cell: str | None = None) -> tuple[ee.Geometry, bool]:
    """Return (roi, is_sector_or_cell_mode).

    Raises ValueError with a user-facing message when the requested
    sector/cell geometry is missing or does not overlap the district.
    There is deliberately NO silent fallback buffer labelled as a
    sector/cell: a wrong boundary silently corrupts every statistic.
    """
    gaul = ee.FeatureCollection("FAO/GAUL/2015/level2")
    district_geom = gaul.filter(
        ee.Filter.And(
            ee.Filter.eq("ADM0_NAME", "Rwanda"),
            ee.Filter.eq("ADM2_NAME", district),
        )
    ).geometry()

    def _intersect(candidate_geojson, label: str) -> ee.Geometry:
        candidate = ee.Geometry(candidate_geojson)
        roi = district_geom.intersection(candidate, maxError=10)
        area = roi.area(maxError=100).getInfo()
        cand_area = candidate.area(maxError=100).getInfo()
        if not area or area <= 0 or (cand_area and area < 0.01 * cand_area):
            raise ValueError(
                f"Boundary for {label} does not overlap {district} district. "
                "This usually means a duplicate place name picked the wrong "
                "geometry. Please report this location so the boundary file "
                "can be fixed; no statistics were computed for a wrong area."
            )
        return roi

    if cell and cell != "All Cells":
        geom = _lookup_geometry(_load_cell_geometries(), district, sector, cell)
        if geom is None:
            raise ValueError(
                f"Cell boundary not found for {cell} ({sector}, {district}). "
                "No statistics were computed; please choose another cell or "
                "report this missing boundary."
            )
        return _intersect(geom, f"cell {cell}"), True

    if sector and sector != "All Sectors":
        geom = _lookup_geometry(_load_sector_geometries(), district, sector)
        if geom is None:
            raise ValueError(
                f"Sector boundary not found for {sector} ({district}). "
                "No statistics were computed; please choose another sector or "
                "report this missing boundary."
            )
        return _intersect(geom, f"sector {sector}"), True

    return district_geom, False

def _is_wet_season(start: date, end: date) -> bool:
    """Wet if the majority of days in [start, end] fall in wet months.

    The previous mid-month average classified the app's own default
    Oct-May window as dry ((10+5)//2 = 7), comparing wet-season crops
    against a dry-season baseline.
    """
    if end < start:
        start, end = end, start
    total_days = (end - start).days + 1
    wet_days = 0
    day = start
    while day <= end:
        if day.month in WET_MONTHS:
            # jump to end of this month or end date, whichever is sooner
            if day.month == 12:
                month_end = date(day.year, 12, 31)
            else:
                month_end = date(day.year, day.month + 1, 1) - timedelta(days=1)
            jump_to = min(month_end, end)
            wet_days += (jump_to - day).days + 1
            day = jump_to + timedelta(days=1)
        else:
            if day.month == 12:
                day = date(day.year + 1, 1, 1)
            else:
                day = date(day.year, day.month + 1, 1)
    return wet_days * 2 > total_days

def _get_cropland_mask(roi: ee.Geometry) -> ee.Image:
    return (
        ee.Image("ESA/WorldCover/v200/2021")
        .select("Map")
        .clip(roi)
        .eq(WORLDCOVER_CROPLAND)
    )

def _add_ndvi(img: ee.Image) -> ee.Image:
    """Add NDVI and NDMI bands to image.
    NDVI = (NIR-Red)/(NIR+Red) using B8, B4
    NDMI = (NIR-SWIR)/(NIR+SWIR) using B8, B11 — vegetation water content
    """
    # Per-pixel cloud/shadow/snow masking via Scene Classification Layer.
    # SCL classes masked out: 3 cloud shadow, 8/9 cloud, 10 cirrus, 11 snow.
    scl = img.select("SCL")
    clear = (
        scl.neq(3).And(scl.neq(8)).And(scl.neq(9))
        .And(scl.neq(10)).And(scl.neq(11))
    )
    img = img.updateMask(clear)
    ndvi = img.normalizedDifference(["B8", "B4"]).rename("NDVI")
    ndmi = img.normalizedDifference(["B8", "B11"]).rename("NDMI")
    return img.addBands([ndvi, ndmi])

def compute_ndvi_anomaly(
    roi: ee.Geometry,
    start: date,
    end: date,
) -> tuple[ee.Image | None, float, float, float, float, int]:
    """
    Returns: (z_score_image, stress_km2, baseline_ndvi, ndmi_mean, rain_pct_mean, n_images)
    NDMI (vegetation water content) is computed alongside NDVI for multi-indicator evidence.
    n_images = number of cloud-free Sentinel-2 images used — drives confidence score.
    """
    s2 = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(roi)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", MAX_CLOUD_PCT))
    )

    total_count = s2.size().getInfo()
    if total_count == 0:
        return None, 0.0, 0.0, 0.0, 0.0, 0

    # NOTE: no ROI-dependent water mask. The previous mask came from
    # s2.first() (an arbitrary earliest scene per ROI), so district and
    # sector computations masked different pixels and stressed area was
    # not monotonic district -> sector. Cropland mask only, identical
    # for every ROI; clouds are masked per-pixel via SCL in _add_ndvi.
    crop_mask     = _get_cropland_mask(roi)
    combined_mask = crop_mask

    s2_both = s2.map(_add_ndvi)
    wet      = _is_wet_season(start, end)

    if wet:
        baseline_filter = ee.Filter.Or(
            ee.Filter.calendarRange(3, 5, "month"),
            ee.Filter.calendarRange(10, 12, "month"),
        )
    else:
        baseline_filter = ee.Filter.Or(
            ee.Filter.calendarRange(1, 2, "month"),
            ee.Filter.calendarRange(6, 9, "month"),
        )

    baseline_ic = (s2_both.select(["NDVI","NDMI"])
                   .filterDate("2019-01-01", "2025-01-01")  # end-exclusive: includes 2024-12-31
                   .filter(baseline_filter))
    # filterDate end is exclusive; +1 day makes the selected end inclusive.
    current_ic  = s2_both.filterDate(str(start), str(end + timedelta(days=1)))
    n_images    = current_ic.size().getInfo()
    if n_images == 0:
        return None, 0.0, 0.0, 0.0, 0.0, 0

    masked_baseline = baseline_ic.map(lambda img: img.updateMask(combined_mask))
    mean_img = masked_baseline.mean()
    std_img  = masked_baseline.reduce(ee.Reducer.stdDev()).rename(["NDVI", "NDMI"])

    # Baseline NDVI mean (for display)
    baseline_stats = mean_img.select("NDVI").reduceRegion(
        reducer=ee.Reducer.mean(), geometry=roi, scale=100, maxPixels=1e8,
    )
    baseline_mean = float(
        ee.Number(baseline_stats.get("NDVI", ee.Number(0))).getInfo() or 0.0
    )

    # Current NDVI and NDMI medians
    current_ndvi = current_ic.select("NDVI").median().updateMask(combined_mask)
    current_ndmi = current_ic.select("NDMI").median().updateMask(combined_mask)

    # Z-score on NDVI (primary stress indicator)
    ndvi_std = std_img.select("NDVI").rename("NDVI")
    z_score  = current_ndvi.subtract(mean_img.select("NDVI")).divide(ndvi_std.max(0.01)).rename("z_score").clip(roi)

    # NDMI anomaly — vegetation water content change vs baseline
    ndmi_baseline_mean = mean_img.select("NDMI")
    ndmi_anomaly_img   = current_ndmi.subtract(ndmi_baseline_mean).clip(roi)
    ndmi_stats = ndmi_anomaly_img.updateMask(combined_mask).reduceRegion(
        reducer=ee.Reducer.mean(), geometry=roi, scale=100, maxPixels=1e8
    )
    ndmi_mean = float(ee.Number(ndmi_stats.get("NDMI", ee.Number(0))).getInfo() or 0.0)

    # Stressed area
    stress_mask = z_score.lt(SEVERE_STRESS_ZSCORE)
    area_dict   = (
        ee.Image.pixelArea().divide(1e6)
        .updateMask(stress_mask)
        .reduceRegion(reducer=ee.Reducer.sum(), geometry=roi, scale=10, maxPixels=1e9, tileScale=4)
    )
    stress_km2 = round(
        float(ee.Number(area_dict.get("area", ee.Number(0))).getInfo() or 0.0), 1
    )

    return z_score, stress_km2, baseline_mean, ndmi_mean, 0.0, n_images

def _rain_anomaly_image(roi: ee.Geometry, start: date, end: date) -> ee.Image:
    """CHIRPS rainfall anomaly % for [start, end] (inclusive) versus the
    mean of the SAME calendar window in baseline years.

    The previous version compared a short selected window against an
    average full year, producing about -92.6% for a ~27-day window
    (27/365 - 1). That was a formula bug, not missing data.
    """
    chirps = ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY").filterBounds(roi)
    duration = end - start
    current_sum = (
        chirps.filterDate(str(start), str(end + timedelta(days=1)))
        .select("precipitation").sum()
    )
    baseline_sums = []
    for year in range(2020, 2025):
        try:
            b_start = date(year, start.month, start.day)
        except ValueError:  # 29 Feb -> 28 Feb in non-leap baseline years
            b_start = date(year, start.month, 28)
        b_end = b_start + duration
        if b_end >= start:
            continue  # never let the baseline overlap the current window
        baseline_sums.append(
            chirps.filterDate(str(b_start), str(b_end + timedelta(days=1)))
            .select("precipitation").sum()
        )
    if not baseline_sums:
        raise ValueError("No non-overlapping baseline years for rainfall window.")
    historical_avg = ee.ImageCollection(baseline_sums).mean()
    anomaly = (
        current_sum.subtract(historical_avg)
        .divide(historical_avg)
        .multiply(100)
        .updateMask(historical_avg.gt(1))  # avoid divide-by-near-zero artefacts
        .clip(roi)
    )
    return anomaly.rename("precipitation")


def compute_rain_anomaly(roi: ee.Geometry, start: date, end: date) -> ee.Image:
    return _rain_anomaly_image(roi, start, end)


def get_soc_layer(roi: ee.Geometry) -> ee.Image:
    return (
        ee.Image("projects/soilgrids-isric/soc_mean")
        .select("soc_0-5cm_mean")
        .divide(SOC_CONVERSION_FACTOR)
        .clip(roi)
    )

def compute_rain_stats(roi: ee.Geometry, start: date, end: date) -> tuple[float | None, str]:
    """Mean same-calendar-window rainfall anomaly % over the ROI.
    Returns (None, label) when it cannot be computed — never a silent 0."""
    try:
        anomaly_img = _rain_anomaly_image(roi, start, end)
        stats = anomaly_img.reduceRegion(
            reducer=ee.Reducer.mean(), geometry=roi, scale=5000, maxPixels=1e8
        )
        val = ee.Number(stats.get("precipitation", ee.Number(0))).getInfo()
        if val is None:
            return None, "— not computed"
        pct = round(float(val), 1)
        if pct < -20:
            label = "🔴 Rainfall Deficit"
        elif pct < -10:
            label = "🟡 Below Normal"
        elif pct > 20:
            label = "🔵 Above Normal"
        else:
            label = "🟢 Near Normal"
        return pct, label
    except Exception as exc:
        logger.warning("Rainfall stats failed: %s", exc)
        return None, "— not computed"


def compute_soc_stats(roi: ee.Geometry) -> tuple[float | None, str]:
    """
    Mean soil organic carbon (g/kg) over cropland in the ROI.
    Indicative bands used by this app: <20 = Low, 20-40 = Medium, >40 = High g/kg.
    These are display bands, not cited FAO thresholds.
    """
    try:
        crop_mask = _get_cropland_mask(roi)
        soc = (
            ee.Image("projects/soilgrids-isric/soc_mean")
            .select("soc_0-5cm_mean")
            .divide(SOC_CONVERSION_FACTOR)
            .updateMask(crop_mask)
            .clip(roi)
        )
        stats = soc.reduceRegion(
            reducer=ee.Reducer.mean(), geometry=roi, scale=250, maxPixels=1e8
        )
        val = ee.Number(stats.get("soc_0-5cm_mean", ee.Number(0))).getInfo()
        if val is None:
            return None, "— not computed"
        soc_val = round(float(val), 1)
        if soc_val < 20:
            label = "🔴 Low SOC (<20 g/kg)"
        elif soc_val < 40:
            label = "🟡 Medium SOC (20-40 g/kg)"
        else:
            label = "🟢 High SOC (>40 g/kg)"
        return soc_val, label
    except Exception as exc:
        logger.warning("SOC stats failed: %s", exc)
        return None, "— not computed"


@st.cache_data(show_spinner=False, ttl=86400)
def get_total_cropland_km2(district: str, sector: str = "All Sectors", cell: str | None = None) -> float:
    roi, _ = build_roi(district, sector, cell)
    crop_mask = _get_cropland_mask(roi)
    area_dict = (
        ee.Image.pixelArea().divide(1e6)
        .updateMask(crop_mask)
        .reduceRegion(reducer=ee.Reducer.sum(), geometry=roi, scale=10, maxPixels=1e9, tileScale=4)
    )
    return round(
        float(ee.Number(area_dict.get("area", ee.Number(0))).getInfo() or 0.0), 1
    )

@st.cache_data(show_spinner=False, ttl=3600)
def get_ndvi_timeseries(
    district: str, sector: str, start_str: str, end_str: str,
    cell: str | None = None,
) -> tuple[pd.DataFrame, float]:
    roi, _ = build_roi(district, sector, cell)
    start  = date.fromisoformat(start_str)
    end    = date.fromisoformat(end_str)
    wet    = _is_wet_season(start, end)

    s2 = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(roi)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", MAX_CLOUD_PCT))
        .map(_add_ndvi)
    )

    ic = s2.filterDate(start_str, str(end + timedelta(days=1)))  # end-inclusive
    if ic.size().getInfo() == 0:
        return pd.DataFrame(), 0.0

    crop_mask = _get_cropland_mask(roi)

    def extract_mean(img: ee.Image) -> ee.Feature:
        masked   = img.select("NDVI").updateMask(crop_mask)
        mean_val = masked.reduceRegion(
            reducer=ee.Reducer.mean(), geometry=roi, scale=100, maxPixels=1e8,
        )
        return ee.Feature(None, {"date": img.date().format("YYYY-MM-dd"), "NDVI": mean_val.get("NDVI")})

    fc      = ic.map(extract_mean).filter(ee.Filter.notNull(["NDVI"]))
    records = [f["properties"] for f in fc.getInfo()["features"]]
    if not records:
        return pd.DataFrame(), 0.0

    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(df["date"])
    df = df.groupby("date")["NDVI"].mean().reset_index().sort_values("date").set_index("date")

    baseline_ic = s2.filterDate("2019-01-01", "2025-01-01").filter(
        ee.Filter.Or(
            ee.Filter.calendarRange(3, 5, "month"),
            ee.Filter.calendarRange(10, 12, "month"),
        )
    ) if wet else s2.filterDate("2019-01-01", "2025-01-01").filter(
        ee.Filter.Or(
            ee.Filter.calendarRange(1, 2, "month"),
            ee.Filter.calendarRange(6, 9, "month"),
        )
    )

    baseline_stats = (
        baseline_ic.select("NDVI").median().updateMask(crop_mask)
        .reduceRegion(reducer=ee.Reducer.mean(), geometry=roi, scale=100, maxPixels=1e8)
    )
    baseline_mean = float(
        ee.Number(baseline_stats.get("NDVI", ee.Number(0))).getInfo() or 0.0
    )

    df["Seasonal Baseline"] = baseline_mean
    return df, baseline_mean


# ─────────────────────────────────────────────────────────────────────────────
# FIELD BOUNDARIES (Fields of the World, 1st Edition, CC BY 4.0)
# ─────────────────────────────────────────────────────────────────────────────
# Verified in STAC 2026-12-21: Rwanda partition
#   https://data.source.coop/ftw/global-data/predictions/vectors/alpha/
#     results-by-admin-conf/admin:country_code=RW/Rwanda.parquet
#   4,145,473 predicted field polygons, 2024-2025, EPSG:4326, CC-BY-4.0.
# The full partition is far too large to scan per Streamlit rerun, so the
# app reads a pre-extracted local cache (ftw_fields_cache.geojson) built
# once with scripts/prepare_ftw_cache.py. If the cache is absent the layer
# shows a plain "not prepared yet" message instead of failing or guessing.
# These are model-predicted field units, NOT cadastral/legal parcels.
FTW_ATTRIBUTION = (
    "Field boundaries: Fields of the World Global Data (1st Edition), "
    "Taylor Geospatial Institute and Microsoft AI for Good Research Lab, "
    "CC BY 4.0. Model predictions, not cadastral parcels."
)
_FTW_CACHE_PATH = os.path.join(os.path.dirname(__file__), "ftw_fields_cache.geojson")
FTW_MAX_POLYGONS = 2000


def _feature_bbox(feature: dict) -> tuple[float, float, float, float] | None:
    coords: list = []

    def _walk(obj):
        if isinstance(obj, (list, tuple)):
            if len(obj) == 2 and all(isinstance(v, (int, float)) for v in obj):
                coords.append(obj)
            else:
                for item in obj:
                    _walk(item)

    _walk(feature.get("geometry", {}).get("coordinates", []))
    if not coords:
        return None
    xs = [c[0] for c in coords]
    ys = [c[1] for c in coords]
    return min(xs), min(ys), max(xs), max(ys)


@st.cache_data(show_spinner=False, ttl=86400)
def load_ftw_fields(bbox: tuple[float, float, float, float]) -> tuple[list[dict], str]:
    """Load FTW predicted fields overlapping bbox from the local cache.

    Returns (features, message). Empty features + explanatory message when
    the cache has not been prepared yet.
    """
    if not os.path.exists(_FTW_CACHE_PATH):
        return [], (
            "Field-boundary cache not prepared yet. Run "
            "scripts/prepare_ftw_cache.py once (see README) to build "
            "ftw_fields_cache.geojson from the FTW Rwanda GeoParquet."
        )
    try:
        with open(_FTW_CACHE_PATH) as f:
            data = json.load(f)
    except Exception as exc:
        return [], f"Field-boundary cache could not be read: {exc}"
    features = data.get("features", []) if isinstance(data, dict) else []
    minx, miny, maxx, maxy = bbox
    selected = []
    for feature in features:
        fb = _feature_bbox(feature)
        if fb is None:
            continue
        if fb[2] < minx or fb[0] > maxx or fb[3] < miny or fb[1] > maxy:
            continue
        selected.append(feature)
        if len(selected) >= FTW_MAX_POLYGONS:
            break
    note = f"{len(selected)} predicted fields shown"
    if len(selected) >= FTW_MAX_POLYGONS:
        note += f" (capped at {FTW_MAX_POLYGONS}; zoom to a cell for fewer, clearer fields)"
    return selected, note


def _point_in_ring(lon: float, lat: float, ring: list) -> bool:
    inside = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i][0], ring[i][1]
        x2, y2 = ring[(i + 1) % n][0], ring[(i + 1) % n][1]
        if (y1 > lat) != (y2 > lat):
            x_cross = x1 + (lat - y1) * (x2 - x1) / (y2 - y1)
            if lon < x_cross:
                inside = not inside
    return inside


def find_field_at(features: list[dict], lon: float, lat: float) -> dict | None:
    """Smallest FTW polygon containing the clicked point, or None."""
    best, best_area = None, None
    for feature in features:
        geom = feature.get("geometry", {})
        polygons = []
        if geom.get("type") == "Polygon":
            polygons = [geom.get("coordinates", [])]
        elif geom.get("type") == "MultiPolygon":
            polygons = geom.get("coordinates", [])
        for polygon in polygons:
            if not polygon or not _point_in_ring(lon, lat, polygon[0]):
                continue
            if any(_point_in_ring(lon, lat, hole) for hole in polygon[1:]):
                continue
            props = feature.get("properties", {})
            area = props.get("metrics:area") or props.get("area_m2") or float("inf")
            if best_area is None or area < best_area:
                best, best_area = feature, area
    return best


def parcel_confidence(clear_pixels: int | None) -> str:
    if not clear_pixels or clear_pixels < 10:
        return "⚠️ Too small / too cloudy for a firm verdict — indicative only"
    if clear_pixels < 30:
        return "🟡 Low confidence (few clear 10 m pixels; mixed edge pixels matter)"
    return "🟢 Moderate confidence (still 10 m pixels; check edges/intercropping)"


def compute_parcel_stats(z_image: ee.Image, geom: ee.Geometry) -> dict:
    """Parcel-level stress stats at native 10 m scale.

    Returns area_ha, clear_pixels, median_z, mean_z, pct_stressed,
    confidence. Values are None when no clear cropland pixels fall inside.
    """
    stressed = z_image.lt(SEVERE_STRESS_ZSCORE).rename("stressed")
    combined = z_image.rename("z_score").addBands(stressed)
    reducer = (
        ee.Reducer.mean()
        .combine(ee.Reducer.median(), sharedInputs=True)
        .combine(ee.Reducer.count(), sharedInputs=True)
    )
    stats = combined.reduceRegion(
        reducer=reducer, geometry=geom, scale=10,
        maxPixels=1e8, tileScale=4,
    ).getInfo() or {}
    area_ha = geom.area(maxError=1).divide(10_000).getInfo()
    clear = stats.get("z_score_count")
    clear = int(clear) if clear is not None else None
    stressed_mean = stats.get("stressed_mean")
    return {
        "area_ha": round(float(area_ha), 3) if area_ha is not None else None,
        "clear_pixels": clear,
        "median_z": stats.get("z_score_median"),
        "mean_z": stats.get("z_score_mean"),
        "pct_stressed": round(float(stressed_mean) * 100, 1) if stressed_mean is not None else None,
        "confidence": parcel_confidence(clear),
    }


def _show_parcel_stats(title: str, stats: dict) -> None:
    st.markdown(f"### {title}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Area", f"{stats['area_ha']} ha" if stats["area_ha"] is not None else "N/A")
    c2.metric("Clear pixels (10 m)", stats["clear_pixels"] if stats["clear_pixels"] is not None else "N/A")
    c3.metric("Median Z-score", f"{round(stats['median_z'], 2)} σ" if stats["median_z"] is not None else "N/A")
    c4.metric("Pixels stressed", f"{stats['pct_stressed']}%" if stats["pct_stressed"] is not None else "N/A")
    st.caption(stats["confidence"])


# ─────────────────────────────────────────────────────────────────────────────
# MAP LEGEND HTML
# ─────────────────────────────────────────────────────────────────────────────
NDVI_LEGEND_HTML = """
<div style="
    position: fixed; top: 80px; right: 10px;
    width: 230px; padding: 12px; border-radius: 6px;
    border: 2px solid #555; background: rgba(255,255,255,0.95);
    font-size: 12px; font-family: sans-serif; z-index: 9999;
    box-shadow: 2px 2px 6px rgba(0,0,0,0.3);">
  <b>Vegetation Z-Score Anomaly</b>
  <span style="color:#555;font-size:10px;"> (cropland only)</span><br><br>
  <span style="display:inline-block;width:14px;height:14px;background:#d7191c;margin-right:6px;border-radius:2px;"></span>Severe Stress (&lt;&minus;1.0 &sigma;)<br>
  <span style="display:inline-block;width:14px;height:14px;background:#fdae61;margin-right:6px;border-radius:2px;"></span>Mild Stress (&minus;1.0 to &minus;0.5 &sigma;)<br>
  <span style="display:inline-block;width:14px;height:14px;background:#ffffbf;margin-right:6px;border-radius:2px;border:1px solid #ccc;"></span>Normal (&plusmn;0.5 &sigma;)<br>
  <span style="display:inline-block;width:14px;height:14px;background:#abd9e9;margin-right:6px;border-radius:2px;"></span>Good Vigor (+0.5 to +1.0 &sigma;)<br>
  <span style="display:inline-block;width:14px;height:14px;background:#2c7bb6;margin-right:6px;border-radius:2px;"></span>High Vigor (&gt;+1.0 &sigma;)<br>
  <hr style="margin:6px 0;border-color:#ddd;">
  <span style="font-size:10px;color:#666;">Sentinel-2 Z-Score · ESA WorldCover</span>
</div>
"""

# ─────────────────────────────────────────────────────────────────────────────
# MAIN APP
# ─────────────────────────────────────────────────────────────────────────────
def main() -> None:
    st.title("🌾 Agri-Scan Rwanda: Crop Health & Climate Intelligence")
    st.markdown(
        "Seasonal Earth Observation & Food Security Monitoring — "
        "Sentinel-2 Z-Score · CHIRPS · SoilGrids · ESA WorldCover. "
        "Sentinel-2 revisits about every 5 days; this is a seasonal "
        "composite, not real-time."
    )

    if not init_earth_engine():
        st.error("⚠️ Earth Engine could not be initialised. Ensure credentials are correct.")
        st.stop()

    supabase = get_supabase()

    # Sidebar Inputs
    st.sidebar.header("📍 Location & Search")
    district = st.sidebar.selectbox("District", list(DISTRICT_SECTORS.keys()))
    sector   = st.sidebar.selectbox("Sector (Umurenge)", ["All Sectors"] + DISTRICT_SECTORS[district])
    
    # Show only cells belonging to selected sector (prevents wrong-district crashes)
    if sector and sector != "All Sectors" and sector in SECTOR_CELLS:
        available_cells = SECTOR_CELLS[sector]
    else:
        available_cells = []
    cell_options = ["All Cells"] + sorted(available_cells)
    selected_cell = st.sidebar.selectbox("Cell (Akagari)", cell_options)
    cell = None if selected_cell == "All Cells" else selected_cell

    st.sidebar.markdown("---")
    village = st.sidebar.text_input("Village (Umudugudu)", placeholder="e.g., Ubumwe")

    st.sidebar.markdown("---")
    upi_input = st.sidebar.text_input("🆔 UPI (Parcel ID)", placeholder="e.g., 3/03/04/01/123")

    st.sidebar.markdown("---")
    st.sidebar.header("📅 Date Range")
    default_end   = date.today() - timedelta(days=1)
    # Default to most recent completed wet season (Oct–May)
    # so Eastern Province districts show meaningful crop stress data
    if default_end.month >= 10:
        default_start = default_end.replace(month=10, day=1)
    elif default_end.month <= 5:
        default_start = date(default_end.year - 1, 10, 1)
    else:
        # Jun-Sep dry season: show previous wet season
        default_start = date(default_end.year - 1, 10, 1)
        default_end   = date(default_end.year, 5, 31)
    start_date = st.sidebar.date_input("Start", default_start)
    end_date   = st.sidebar.date_input("End",   default_end)

    if start_date >= end_date:
        st.sidebar.error("Start date must be before end date.")
        st.stop()

    st.sidebar.markdown("---")
    st.sidebar.header("🛰️ Map Layers")
    show_ndvi = st.sidebar.checkbox("Crop Vigor Z-Score Anomaly (Sentinel-2)", value=True)
    show_rain = st.sidebar.checkbox("Rainfall Anomaly % (CHIRPS)",    value=False)
    show_soc  = st.sidebar.checkbox("Soil Organic Carbon (SoilGrids)", value=False)
    show_fields = st.sidebar.checkbox("Field boundaries (FTW predicted fields)", value=False)
    if show_fields:
        st.sidebar.caption(FTW_ATTRIBUTION)

    try:
        roi, is_sector_mode = build_roi(district, sector, cell)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()
    location_label = cell if (cell and cell != 'All Cells') else (sector if is_sector_mode else district)
    wet            = _is_wet_season(start_date, end_date)
    season_label   = "🌧️ Wet Season" if wet else "☀️ Dry Season"

    with st.spinner("Computing geospatial indicators..."):
        ndvi_anomaly, stress_km2, baseline_mean, ndmi_mean, _, n_images = compute_ndvi_anomaly(roi, start_date, end_date)
        total_cropland_km2 = get_total_cropland_km2(district, sector, cell)
        stress_pct = round((stress_km2 / total_cropland_km2 * 100), 1) if total_cropland_km2 > 0 else 0.0
        rain_anomaly = compute_rain_anomaly(roi, start_date, end_date)
        soc_layer = get_soc_layer(roi)
        # Always compute rain/SOC stats so evidence/CSV never show silent
        # zeros for layers that were merely unchecked.
        rain_pct, rain_label = compute_rain_stats(roi, start_date, end_date)
        soc_val, soc_label   = compute_soc_stats(roi)

    if ndvi_anomaly is None or n_images == 0:
        st.warning(
            "No Sentinel-2 scenes in the selected date range for this area "
            "(scene cloud cover < 30%). Widen the date range; no stress "
            "statistics are shown for an empty window."
        )

    # UPI / Parcel Lookup
    map_center = [-1.9403, 29.8739]
    zoom_level = 11
    parcel_data = None
    upi = upi_input.strip()

    if upi and not supabase:
        st.sidebar.warning(
            "UPI lookup is not configured (Supabase secrets missing). "
            "Draw a boundary or select a predicted field instead."
        )
    if upi and supabase:
        try:
            resp = supabase.table("parcels").select("*").eq("upi", upi).execute()
            if resp.data:
                parcel_data = resp.data[0]
                if parcel_data.get("latitude") is None or parcel_data.get("longitude") is None:
                    st.sidebar.warning(f"UPI '{upi}' found but has no coordinates stored.")
                    parcel_data = None
                else:
                    map_center  = [parcel_data["latitude"], parcel_data["longitude"]]
                    zoom_level  = 18
                    st.sidebar.success(f"🎯 {parcel_data.get('village','')} ({parcel_data.get('sector','')})")
                    st.sidebar.caption(
                        "UPI result is location only — no parcel geometry is "
                        "stored yet. Draw the boundary or select a predicted "
                        "field for parcel statistics."
                    )
            else:
                st.sidebar.warning(f"UPI '{upi}' not found.")
        except Exception as exc:
            st.sidebar.error(f"Supabase: {exc}")

    if parcel_data is None:
        try:
            coords     = roi.centroid(maxError=1).coordinates().getInfo()
            map_center = [coords[1], coords[0]]
            zoom_level = 14 if is_sector_mode else 11
        except Exception:
            pass

    # KPI Row
    if stress_pct > HIGH_ALERT_PCT:
        alert_label, alert_color = "🔴 High Alert", "inverse"
    elif stress_pct > MODERATE_ALERT_PCT:
        alert_label, alert_color = "🟡 Moderate", "off"
    else:
        alert_label, alert_color = "🟢 Normal", "normal"

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Selected Area", location_label)
    k2.metric("Season", season_label)
    k3.metric("Cropland Stress", f"{stress_km2} km²  ({stress_pct}%)", delta=alert_label, delta_color=alert_color)
    k4.metric("Total Cropland Area", f"{total_cropland_km2} km²", delta=f"Baseline NDVI {round(baseline_mean, 3)}" if baseline_mean else "—")

    # Confidence score based on number of cloud-free images
    if n_images >= 8:
        confidence_label = "🟢 High ({} images)".format(n_images)
        confidence_color = "normal"
    elif n_images >= 3:
        confidence_label = "🟡 Medium ({} images)".format(n_images)
        confidence_color = "off"
    elif n_images > 0:
        confidence_label = "🔴 Low ({} images)".format(n_images)
        confidence_color = "inverse"
    else:
        confidence_label = "⚠️ No data"
        confidence_color = "inverse"

    # NDMI interpretation
    if ndmi_mean < -0.15:
        ndmi_label = "🔴 Severe water stress"
    elif ndmi_mean < -0.05:
        ndmi_label = "🟡 Mild water stress"
    elif ndmi_mean > 0.05:
        ndmi_label = "🔵 Good water content"
    else:
        ndmi_label = "🟢 Normal water content"

    kn1, kn2 = st.columns(2)
    kn1.metric("Data Confidence", confidence_label,
               delta="Sentinel-2 scenes in window (scene cloud <30%, SCL pixel masking)",
               delta_color=confidence_color)
    kn2.metric("Vegetation Water (NDMI)", f"{round(ndmi_mean, 3):+.3f}",
               delta=ndmi_label,
               delta_color="inverse" if ndmi_mean < -0.05 else "normal")

    if show_rain or show_soc:
        kr1, kr2 = st.columns(2)
        if show_rain:
            kr1.metric("Rainfall Anomaly", f"{rain_pct}%" if rain_pct is not None else "N/A", delta=rain_label,
                       delta_color="inverse" if (rain_pct is not None and rain_pct < -20) else ("off" if (rain_pct is not None and rain_pct < -10) else "normal"))
        if show_soc:
            kr2.metric("Soil Organic Carbon", f"{soc_val} g/kg" if soc_val is not None else "N/A", delta=soc_label,
                       delta_color="inverse" if (soc_val is not None and soc_val < 20) else ("off" if (soc_val is not None and soc_val < 40) else "normal"))

    st.markdown("---")

    # Map Creation
    fmap = folium.Map(location=map_center, zoom_start=zoom_level, tiles="OpenStreetMap")
    folium.TileLayer(
        tiles="https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}",
        attr="Google",
        name="Google Satellite Hybrid",
    ).add_to(fmap)

    try:
        folium.GeoJson(
            roi.getInfo(),
            name=f"{location_label} Boundary",
            style_function=lambda _: {
                "fillColor":   "#ffd700" if is_sector_mode else "#2c7bb6",
                "color":       "#ff8c00" if is_sector_mode else "#1d4ed8",
                "weight":      3,
                "fillOpacity": 0.15,
            },
            tooltip=f"{('Cell' if cell else 'Sector') if is_sector_mode else 'District'}: {location_label}",
        ).add_to(fmap)
    except Exception as exc:
        logger.warning("ROI boundary error: %s", exc)

    if parcel_data:
        folium.Marker(
            location=map_center,
            popup=f"<b>UPI:</b> {upi}<br><b>Village:</b> {parcel_data.get('village','—')}",
            icon=folium.Icon(color="red", icon="info-sign"),
        ).add_to(fmap)

    if show_ndvi and ndvi_anomaly is not None:
        add_ee_layer(fmap, ndvi_anomaly, {"min": -2.0, "max": 2.0, "palette": ["d7191c", "fdae61", "ffffbf", "abd9e9", "2c7bb6"]}, "Crop Vigor Z-Score Anomaly")

    if show_rain:
        add_ee_layer(fmap, rain_anomaly, {"min": -50, "max": 50, "palette": ["a6611a", "dfc27d", "f5f5f5", "80cdc1", "018571"]}, "Rainfall Anomaly %")

    if show_soc:
        add_ee_layer(fmap, soc_layer, {"min": 5, "max": 60, "palette": ["f5f5f5", "c7e9c0", "74c476", "238b45", "00441b"]}, "Soil Organic Carbon (g/kg)")

    ftw_features: list[dict] = []
    if show_fields:
        if not is_sector_mode:
            st.info(
                "Field boundaries are shown at sector/cell level only — "
                "a whole district contains far too many predicted fields "
                "to draw usefully. Select a sector or cell."
            )
        else:
            try:
                bounds = roi.bounds(maxError=10).coordinates().getInfo()[0]
                xs = [c[0] for c in bounds]
                ys = [c[1] for c in bounds]
                ftw_features, ftw_note = load_ftw_fields((min(xs), min(ys), max(xs), max(ys)))
                st.caption(f"{ftw_note}. {FTW_ATTRIBUTION} Click a field to scan it.")
                if ftw_features:
                    folium.GeoJson(
                        {"type": "FeatureCollection", "features": ftw_features},
                        name="FTW predicted fields",
                        style_function=lambda _: {
                            "color": "#ffffff", "weight": 1,
                            "fillColor": "#ffffff", "fillOpacity": 0.05,
                        },
                        tooltip=folium.GeoJsonTooltip(
                            fields=["metrics:area", "confidence"],
                            aliases=["Area (m²)", "FTW confidence"],
                            localize=True,
                        ) if all(
                            "metrics:area" in f.get("properties", {})
                            for f in ftw_features[:1]
                        ) else None,
                    ).add_to(fmap)
            except Exception as exc:
                st.warning(f"Field boundaries unavailable: {exc}")
    selected_field = st.session_state.get("selected_field")
    if selected_field:
        folium.GeoJson(
            selected_field,
            name="Selected field",
            style_function=lambda _: {
                "color": "#ff0000", "weight": 3,
                "fillColor": "#ff0000", "fillOpacity": 0.15,
            },
        ).add_to(fmap)

    folium.LayerControl(collapsed=False).add_to(fmap)
    fmap.get_root().html.add_child(folium.Element(NDVI_LEGEND_HTML))

    Draw(
        export=False,
        position="topleft",
        draw_options={"polyline": False, "rectangle": True, "polygon": True, "circle": False, "marker": True, "circlemarker": False},
    ).add_to(fmap)

    map_data = st_folium(
        fmap, use_container_width=True, height=540, key="farm_map",
        returned_objects=["last_active_drawing", "last_clicked"],
    )

    # Click-to-select an FTW predicted field
    if show_fields and ftw_features and map_data and map_data.get("last_clicked"):
        clicked = map_data["last_clicked"]
        found = find_field_at(ftw_features, clicked["lng"], clicked["lat"])
        if found is not None:
            st.session_state["selected_field"] = found
            selected_field = found
    if selected_field and ndvi_anomaly is not None:
        try:
            field_geom = ee.Geometry(selected_field["geometry"])
            _show_parcel_stats(
                "🎯 Selected Field Analytics (FTW predicted field)",
                compute_parcel_stats(ndvi_anomaly, field_geom),
            )
            st.caption(FTW_ATTRIBUTION)
            if st.button("Clear selected field"):
                st.session_state.pop("selected_field", None)
                st.rerun()
        except Exception as exc:
            st.warning(f"Selected field metrics error: {exc}")

    # Location Details Section
    st.markdown("### 📍 Farm Location Details")
    lc1, lc2, lc3, lc4 = st.columns(4)
    lc1.metric("Sector (Umurenge)", location_label)
    lc2.metric("Cell (Akagari)", cell or "Not specified")
    lc3.metric("Village (Umudugudu)", village or "Not specified")
    lc4.metric("UPI Parcel ID", upi or "Draw on map")

    # Plot analytics based on drawn geometry (same stats as selected field)
    plot_z_val: float | None = None
    if map_data and map_data.get("last_active_drawing"):
        drawing = map_data["last_active_drawing"]
        try:
            geom_type = drawing["geometry"]["type"]
            coords    = drawing["geometry"]["coordinates"]
            farm_geom = ee.Geometry.Polygon(coords) if geom_type == "Polygon" else ee.Geometry.Point(coords).buffer(50)
            if ndvi_anomaly is not None:
                stats = compute_parcel_stats(ndvi_anomaly, farm_geom)
                plot_z_val = stats["median_z"]
                _show_parcel_stats("🎯 Drawn Plot Analytics", stats)
                if stats["clear_pixels"] is None or stats["clear_pixels"] == 0:
                    st.warning(
                        "No clear cropland pixels inside the drawn boundary "
                        "in this date range — widen the dates or check the "
                        "boundary covers cropland."
                    )
            else:
                st.info("Drawn boundary received, but no stress image is available for this date range.")
        except Exception as exc:
            st.warning(f"Plot metrics error: {exc}")

    st.markdown("---")

    # Time-Series + Agronomic Advisory
    chart_col, advisory_col = st.columns([2, 1])

    with chart_col:
        st.subheader(f"📈 Cropland NDVI — {location_label}  ({season_label})")
        try:
            with st.spinner("Fetching time-series…"):
                ts_df, ts_baseline = get_ndvi_timeseries(district, sector, str(start_date), str(end_date), cell)

            if ts_df.empty:
                st.info("No Sentinel-2 observations in the selected range.")
            else:
                st.line_chart(ts_df[["NDVI", "Seasonal Baseline"]], y_label="NDVI")
                st.caption(f"Cropland NDVI · Baseline = {season_label} median 2019–2024 ({round(ts_baseline, 3)}).")
        except Exception as exc:
            st.warning(f"Time-series error: {exc}")

    with advisory_col:
        st.subheader("💡 Agronomic Advisory")
        # Evidence panel — explains WHY the alert is firing
        with st.expander("🔍 Why is this alert firing?", expanded=stress_pct > HIGH_ALERT_PCT):
            st.markdown("**Evidence summary:**")
            ev = []
            if stress_pct > HIGH_ALERT_PCT:
                ev.append(f"• **NDVI Z-score:** {stress_pct}% of cropland below −1σ threshold (app high-alert band: >15%; validate locally before acting)")
            elif stress_pct > MODERATE_ALERT_PCT:
                ev.append(f"• **NDVI Z-score:** {stress_pct}% of cropland below −1σ (moderate concern)")
            else:
                ev.append(f"• **NDVI Z-score:** {stress_pct}% stressed — within normal seasonal variation")

            if ndmi_mean < -0.15:
                ev.append(f"• **NDMI:** {round(ndmi_mean,3):+.3f} — significant vegetation water deficit detected")
            elif ndmi_mean < -0.05:
                ev.append(f"• **NDMI:** {round(ndmi_mean,3):+.3f} — mild reduction in vegetation water content")
            else:
                ev.append(f"• **NDMI:** {round(ndmi_mean,3):+.3f} — vegetation water content within normal range")

            if rain_pct is None:
                ev.append("• **Rainfall:** not computed for this window — do not treat as zero")
            elif rain_pct < -20:
                ev.append(f"• **Rainfall:** {rain_pct}% vs same-calendar-window baseline — corroborates crop stress")
            elif rain_pct < -10:
                ev.append(f"• **Rainfall:** {rain_pct}% vs same-calendar-window baseline — possible contributing factor")
            else:
                ev.append(f"• **Rainfall:** {rain_pct}% vs same-calendar-window baseline — rainfall not a primary stress driver")

            if n_images < 3:
                ev.append(f"• **⚠️ Confidence:** Only {n_images} Sentinel-2 scene(s) in window — interpret with caution")
            else:
                ev.append(f"• **Confidence:** Based on {n_images} Sentinel-2 scenes in window, SCL cloud/shadow pixels masked")

            ev.append(f"• **Baseline:** {season_label} mean NDVI 2019–2024 = {round(baseline_mean,3)} (current window is a median; z-score uses baseline mean/std)")
            for e in ev:
                st.markdown(e)
        if stress_pct > HIGH_ALERT_PCT:
            st.warning(f"**🔴 High Alert:** {stress_km2} km² (**{stress_pct}% of cropland**) under severe stress.")
            st.markdown("- **Field inspection:** Dispatch extension agents.\n- **Irrigation:** Prioritise deficit zones.\n- **Fertiliser:** Check nitrogen in stressed parcels.")
        elif stress_pct > MODERATE_ALERT_PCT:
            st.info(f"**🟡 Moderate Alert:** {stress_km2} km² ({stress_pct}% of cropland) showing stress.")
            st.markdown("- **Spot checks:** Visit highlighted cells within the week.\n- **Cross-check:** Compare with CHIRPS rainfall layer.")
        else:
            st.success(f"**🟢 Stable:** {stress_pct}% cropland stressed — within normal variation.")
            st.markdown("- **Routine monitoring:** Continue bi-weekly tracking.")

    # Farmer Summary & Export Options
    st.markdown("---")
    st.subheader("🌾 Farmer-Friendly Summary (Amakuru y'Ubuhinzi)")
    fc1, fc2 = st.columns(2)
    with fc1:
        st.markdown("#### 🚦 Simple Field Status")
        if plot_z_val is not None:
            if plot_z_val < SEVERE_STRESS_ZSCORE:
                st.error("🔴 **Urgent:** Heavy crop stress. Check moisture or pests immediately.")
            elif plot_z_val < -0.5:
                st.warning("🟡 **Caution:** Growth slowing. Check soil nutrients or water.")
            else:
                st.success("🟢 **Thriving:** Crops healthy. Keep up regular management!")
        else:
            st.info("💡 Draw your farm boundary on the map for a personalised health check.")

    with fc2:
        st.markdown("#### 📱 Extension Alert")
        sms = f"Agri-Scan [{location_label}] {season_label}: "
        if stress_pct > HIGH_ALERT_PCT:
            sms += f"🔴 {stress_pct}% of cropland under severe Z-score stress. Contact agronomist."
        elif stress_pct > MODERATE_ALERT_PCT:
            sms += f"🟡 {stress_pct}% of cropland showing stress. Monitor closely."
        else:
            sms += "✅ Conditions stable. Routine monitoring advised."
        st.info(sms)

    # ── Exports ───────────────────────────────────────────────────────────────
    st.sidebar.markdown("---")
    st.sidebar.header("📥 Export")
    try:
        st.sidebar.download_button(
            "⬇ Boundary (GeoJSON)",
            data=json.dumps(roi.getInfo()),
            file_name=f"boundary_{location_label.lower().replace(' ','_')}.geojson",
            mime="application/json",
        )
    except Exception as exc:
        st.sidebar.warning(f"GeoJSON unavailable: {exc}")

    summary = pd.DataFrame([{
        "District":              district,
        "Sector":                sector,
        "Cell":                  cell or "All",
        "Season":                "Wet" if wet else "Dry",
        "Start Date":            start_date,
        "End Date":              end_date,
        "Total Cropland km2":    total_cropland_km2,
        "Stressed km2":          stress_km2,
        "Stressed %":            stress_pct,
        "Alert Level":           alert_label,
        "Baseline NDVI":         round(baseline_mean, 3),
        "Rainfall Anomaly %":    rain_pct if rain_pct is not None else "not computed",
        "SOC g/kg":              soc_val if soc_val is not None else "not computed",
    }])
    st.sidebar.download_button(
        "⬇ Summary (CSV)",
        data=summary.to_csv(index=False).encode("utf-8"),
        file_name="agri_scan_summary.csv",
        mime="text/csv",
    )

    st.sidebar.markdown("---")
    st.sidebar.caption(
        "Agri-Scan Rwanda v4.0 · Nshuti Aimé · IUSS Pavia\n\n"
        "Sentinel-2 Z-Score · CHIRPS · SoilGrids · ESA WorldCover · FTW field boundaries (CC BY 4.0)"
    )


if __name__ == "__main__":
    main()