"""Starter data. Facts carry a source; every price the platform assumed itself says so."""
import db

MAX_URL = "https://www.maxhealthcare.in/international/en/costs"
MT_URL = "https://medicaltourism.com/compare-prices"

# slug, name, summary, sights
CITIES = [
 ("delhi-ncr","Delhi NCR","India's capital region, including Gurugram, with a large international airport.","Humayun's Tomb|Qutub Minar|Lodhi Garden|Day trip to the Taj Mahal (only if medically cleared)"),
 ("mumbai","Mumbai","Coastal financial capital with strong direct links to the Middle East and Africa.","Marine Drive|Gateway of India|CSMVS Museum"),
 ("chennai","Chennai","Long-established medical hub on the south-east coast.","Marina Beach|Kapaleeshwarar Temple|Mahabalipuram"),
 ("bengaluru","Bengaluru","Milder climate that many patients find comfortable for recovery.","Lalbagh Gardens|Cubbon Park|Bangalore Palace"),
 ("hyderabad","Hyderabad","Large hospital cluster with a strong Arabic-speaking visitor tradition.","Charminar|Golconda Fort|Hussain Sagar"),
 ("ahmedabad","Ahmedabad","UNESCO World Heritage old city and a growing healthcare centre.","Sabarmati Ashram|Adalaj Stepwell|Kankaria Lake"),
 ("kolkata","Kolkata","Close to Bangladesh and Nepal, with familiar language and food for Bengali speakers.","Victoria Memorial|Indian Museum|Princep Ghat"),
 ("kochi","Kochi","Relaxed port city in Kerala, well connected to the Gulf.","Fort Kochi|Backwater cruise|Mattancherry Palace"),
]

B, O = "both", "one"
# slug, name, city, area, website, jci, departments
HOSPITALS = [
 ("medanta-gurugram","Medanta - The Medicity","delhi-ncr","Sector 38, Gurugram","https://www.medanta.org",B,"Cardiology|Orthopedics|Oncology|Neurology|Transplant|Gastroenterology|Spine"),
 ("max-saket","Max Super Speciality Hospital, Saket","delhi-ncr","Saket, New Delhi","https://www.maxhealthcare.in",B,"Cardiology|Orthopedics|Oncology|Neurology|Transplant|Gastroenterology|Spine|Cosmetic|Dental|Ophthalmology"),
 ("indraprastha-apollo","Indraprastha Apollo Hospital","delhi-ncr","Sarita Vihar, New Delhi","https://www.apollohospitals.com",B,"Cardiology|Orthopedics|Oncology|Neurology|Transplant|Gastroenterology|Spine|Cosmetic"),
 ("fortis-gurugram","Fortis Memorial Research Institute","delhi-ncr","Gurugram","https://www.fortishealthcare.com",B,"Cardiology|Orthopedics|Oncology|Neurology|Transplant|Gastroenterology|Spine"),
 ("kokilaben-mumbai","Kokilaben Dhirubhai Ambani Hospital","mumbai","Andheri West, Mumbai","https://www.kokilabenhospital.com",B,"Cardiology|Orthopedics|Oncology|Neurology|Transplant|Gastroenterology|Spine"),
 ("asian-heart-mumbai","Asian Heart Institute","mumbai","Bandra Kurla Complex, Mumbai","https://asianheartinstitute.org",B,"Cardiology"),
 ("fortis-mulund","Fortis Hospital, Mulund","mumbai","Mulund, Mumbai","https://www.fortishealthcare.com",B,"Cardiology|Orthopedics|Oncology|Neurology|Transplant"),
 ("apollo-chennai","Apollo Hospitals, Greams Road","chennai","Thousand Lights, Chennai","https://www.apollohospitals.com",B,"Cardiology|Orthopedics|Oncology|Neurology|Transplant|Gastroenterology|Spine"),
 ("mgm-chennai","MGM Healthcare","chennai","Aminjikarai, Chennai","https://mgmhealthcare.in",B,"Cardiology|Orthopedics|Neurology|Transplant|Gastroenterology"),
 ("apollo-proton-chennai","Apollo Proton Cancer Centre","chennai","Taramani, Chennai","https://www.apollohospitals.com",B,"Oncology"),
 ("narayana-bengaluru","Narayana Health City","bengaluru","Bommasandra, Bengaluru","https://www.narayanahealth.org",B,"Cardiology|Orthopedics|Oncology|Neurology|Transplant|Gastroenterology"),
 ("apollo-hyderabad","Apollo Hospitals, Jubilee Hills","hyderabad","Jubilee Hills, Hyderabad","https://www.apollohospitals.com",B,"Cardiology|Orthopedics|Oncology|Neurology|Transplant|Gastroenterology|Spine"),
 ("yashoda-hyderabad","Yashoda Hospitals","hyderabad","Hyderabad","https://www.yashodahospitals.com",B,"Cardiology|Orthopedics|Oncology|Neurology|Transplant|Gastroenterology"),
 ("kims-sunshine-hyderabad","KIMS-Sunshine Hospitals","hyderabad","Hyderabad","",None,"Orthopedics|Spine"),
 ("marengo-cims","Marengo CIMS Hospital","ahmedabad","Science City Road, Ahmedabad","https://www.cims.org",B,"Cardiology|Orthopedics|Oncology|Neurology|Transplant|Gastroenterology"),
 ("apollo-ahmedabad","Apollo Hospitals International","ahmedabad","Bhat, Gandhinagar","https://www.apollohospitals.com",B,"Cardiology|Orthopedics|Oncology|Neurology|Transplant|Gastroenterology"),
 ("shalby-ahmedabad","Shalby Hospital, SG Road","ahmedabad","SG Highway, Ahmedabad","https://www.shalby.org",O,"Orthopedics|Spine"),
 ("apollo-kolkata","Apollo Multispeciality Hospitals","kolkata","EM Bypass, Kolkata","https://www.apollohospitals.com",B,"Cardiology|Orthopedics|Oncology|Neurology|Transplant|Gastroenterology"),
 ("desun-kolkata","Desun Hospital","kolkata","Kasba, Kolkata","",B,"Cardiology|Neurology|Orthopedics|Gastroenterology"),
 ("aster-kochi","Aster Medcity","kochi","Cheranalloor, Kochi","https://www.asterhospitals.in",B,"Cardiology|Orthopedics|Oncology|Neurology|Transplant|Gastroenterology|Spine"),
 ("rajagiri-kochi","Rajagiri Hospital","kochi","Aluva, Kochi","https://www.rajagirihospital.com",B,"Cardiology|Orthopedics|Oncology|Neurology|Transplant|Gastroenterology"),
 ("amrita-kochi","Amrita Hospital","kochi","Edappally, Kochi","https://www.amritahospitals.org",O,"Cardiology|Orthopedics|Oncology|Neurology|Transplant|Gastroenterology|Fertility"),
]
JCI = {B:"Listed in two third-party JCI directories (checked Dec 2026)",
       O:"Listed in one of two third-party directories - confirm with JCI", None:"Not verified"}

# slug,name,dept,low,(source),us,th,tr,sg,hosp_days,stay,recovery,summary,when,options
T = [
 ("knee-replacement","Knee replacement (one knee)","Orthopedics",4800,"max",35000,14000,10400,16000,5,18,"Walking with support within days; most activity returns over 3-6 months.","Damaged joint surfaces are replaced with metal and plastic implants.","Advanced arthritis or injury with pain that persists despite medicines and physiotherapy.","Total replacement|Partial replacement|Robotic-assisted surgery"),
 ("hip-replacement","Hip replacement (one side)","Orthopedics",5500,"max",40364,17000,13900,13900,5,18,"Assisted walking early; fuller recovery over 3-6 months.","The worn ball-and-socket joint is replaced with an implant.","Arthritis, fracture or loss of blood supply to the hip.","Total replacement|Hip resurfacing|Minimally invasive approach"),
 ("heart-bypass","Heart bypass surgery (CABG)","Cardiology",4700,"max",123000,15000,13900,17200,8,21,"Light activity in weeks; full recovery often 2-3 months.","Healthy vessels are grafted to route blood around blocked coronary arteries.","Severe or multiple coronary blockages.","On-pump CABG|Off-pump (beating heart) CABG|Minimally invasive CABG"),
 ("angioplasty","Coronary angioplasty","Cardiology",3800,"max",28200,4200,4800,13400,2,8,"Many return to light activity within about a week.","A balloon and usually a stent open a narrowed heart artery through a catheter.","Angina or heart attack caused by a narrowed artery.","Drug-eluting stent|Balloon angioplasty"),
 ("valve-replacement","Heart valve replacement","Cardiology",7200,"max",170000,17200,17200,16900,8,24,"Usually 2-3 months; lifelong follow-up is needed.","A diseased heart valve is replaced with a mechanical or tissue valve.","Severe valve narrowing or leakage.","Mechanical valve|Tissue valve|Catheter-based valve in selected patients"),
 ("radiation-therapy","Cancer radiotherapy (IMRT)","Oncology",3800,"max",None,None,None,None,1,42,"Treatment runs in sessions over several weeks; side effects vary.","Precisely shaped radiation beams target a tumour.","When an oncology team advises radiation alone or with surgery or chemotherapy.","IMRT|IGRT|Proton therapy (select centres, costs much more)"),
 ("craniotomy","Brain surgery (craniotomy)","Neurology",7000,"max",None,None,None,None,7,24,"Weeks to months, depending on the condition.","Part of the skull is opened to treat a problem in the brain.","Tumours, bleeding, aneurysm or other lesions.","Microsurgery|Awake craniotomy|Endoscopic approaches"),
 ("kidney-transplant","Kidney transplant","Transplant",13000,"max",None,None,None,None,10,60,"About 3 months of close monitoring; lifelong medicines.","A healthy donor kidney replaces the function of failed kidneys.","End-stage kidney disease. Foreign patients need a legally eligible related donor and government-mandated approval.","Living related donor|Robotic transplant"),
 ("liver-transplant","Liver transplant (adult)","Transplant",23000,"max",None,None,None,None,18,75,"Several months; lifelong medicines and follow-up.","A diseased liver is replaced with all or part of a donor liver.","Liver failure or selected liver cancers. Donor eligibility and government approval rules apply.","Living donor transplant|Deceased donor (access for foreigners is very limited)"),
 ("rhinoplasty","Rhinoplasty","Cosmetic",2400,"mt",6500,3300,3100,2200,1,10,"Splint for about a week; swelling settles over months.","Surgery to reshape the nose or improve breathing through it.","Cosmetic preference or structural breathing problems.","Open rhinoplasty|Closed rhinoplasty"),
 ("ivf","IVF cycle","Fertility",2500,"mt",12400,4100,5200,14900,1,21,"Short recovery after egg retrieval; pregnancy test about two weeks after transfer.","Eggs are fertilised in a laboratory and an embryo is transferred to the uterus.","Infertility from tubal, ovulation, sperm or unexplained causes. Indian law restricts who may access it: confirm eligibility first.","IVF|ICSI|Frozen embryo transfer"),
 ("dental-implant","Dental implant (one tooth)","Dental",900,"mt",2500,1720,1100,2700,0,7,"Healing of the implant in bone takes months, often needing a second visit.","A titanium post anchors an artificial tooth.","Missing teeth with enough healthy jaw bone.","Single implant|Implant-supported bridge|All-on-4"),
 ("lasik","LASIK (both eyes)","Ophthalmology",1800,"max2",4000,2310,1700,3800,0,6,"Vision usually improves within days.","Laser reshaping of the cornea to reduce the need for glasses.","Stable short-sight, long-sight or astigmatism in suitable corneas.","LASIK|SMILE|PRK"),
 ("cataract","Cataract surgery (one eye)","Ophthalmology",1500,"mt",3500,1800,1600,3250,0,7,"Most daily activity resumes within days.","The cloudy natural lens is replaced with a clear artificial lens.","Cataract that interferes with daily life.","Phacoemulsification|Laser-assisted surgery|Choice of lens implant"),
 ("sleeve-gastrectomy","Sleeve gastrectomy","Gastroenterology",5500,"max",16500,9900,12900,11500,4,14,"Back to light work in 2-3 weeks; long-term diet follow-up.","Part of the stomach is removed to support weight loss.","Severe obesity, after specialist assessment.","Laparoscopic sleeve|Gastric bypass"),
 ("spinal-fusion","Spinal fusion","Spine",5500,"max",110000,9500,16800,12800,5,18,"Bone fusion continues for 6-12 months.","Two or more vertebrae are joined to stop painful or unstable movement.","Instability, deformity or nerve compression not helped by other care.","Open fusion|Minimally invasive fusion"),
]
FAQ = ("Can I get a fixed price before travelling?::Hospitals give a written estimate after reviewing your reports. The final bill can change with your condition, implants, room type and complications.\n"
       "What should I send for a medical opinion?::Recent reports, scans, a list of medicines and a short medical history.\n"
       "When can I fly home?::Only when your treating doctor says you are fit to fly. Keep your return ticket flexible.")

# slug,name,hospital,dept,title,quals,note,expertise,url
DOCTORS = [
 ("ashok-rajgopal","Dr. Ashok Rajgopal","medanta-gurugram","Orthopedics","Group Chairman, Institute of Musculoskeletal Disorders and Orthopaedics","MBBS, MS, MCh, FRCS (Edinburgh)",40,"In independent orthopaedic practice since 1985","Knee surgery|Joint replacement","https://en.wikipedia.org/wiki/Ashok_Rajgopal"),
 ("subash-gupta","Dr. Subash Gupta","max-saket","Transplant","Chairman, Max Centre of Liver and Biliary Sciences","MS (General Surgery, AIIMS), FRCS","","Liver transplant programme work since at least 1998","Liver transplantation|Hepatobiliary surgery","https://en.wikipedia.org/wiki/Subash_Gupta"),
 ("devi-shetty","Dr. Devi Shetty","narayana-bengaluru","Cardiology","Founder and Chairman, Narayana Health","MBBS, MS, FRCS (England)","","Cardiac surgeon practising in India since 1989","Cardiac surgery|Paediatric heart surgery","https://en.wikipedia.org/wiki/Devi_Shetty"),
 ("ramakanta-panda","Dr. Ramakanta Panda","asian-heart-mumbai","Cardiology","Founder and Chairman; cardiovascular and thoracic surgeon","","","","Cardiovascular surgery","https://asianheartinstitute.org/meet-our-doctors/cardiac-surgeon-in-mumbai/"),
 ("vikram-shah","Dr. Vikram I. Shah","shalby-ahmedabad","Orthopedics","Director, Joint Replacement Surgery","MS (Orthopaedics)",30,"Over 30 years, per hospital profile","Joint replacement","https://www.shalby.org/doctors/dr-vikram-shah/"),
 ("dhiren-shah","Dr. Dhiren Shah","marengo-cims","Cardiology","Cardiothoracic surgeon","","","","Cardiothoracic and vascular surgery","https://en.wikipedia.org/wiki/Dhiren_Shah"),
 ("gurava-reddy","Dr. A. V. Gurava Reddy","kims-sunshine-hyderabad","Orthopedics","Managing Director and Chief Joint Replacement Surgeon","MBBS, D.Ortho, DNB, MCh (Ortho), FRCS","","","Joint replacement","https://en.wikipedia.org/wiki/A._V._Gurava_Reddy"),
]

# category, code, name, unit, price (USD), note
A = "Planning assumption - not a live quote"
OPTIONS = [
 ("flight","Kenya","Kenya (Nairobi)","per_person",700,A),("flight","Nigeria","Nigeria (Lagos)","per_person",1100,A),
 ("flight","Ethiopia","Ethiopia (Addis Ababa)","per_person",650,A),("flight","Tanzania","Tanzania (Dar es Salaam)","per_person",750,A),
 ("flight","Bangladesh","Bangladesh (Dhaka)","per_person",250,A),("flight","Nepal","Nepal (Kathmandu)","per_person",250,A),
 ("flight","Sri Lanka","Sri Lanka (Colombo)","per_person",250,A),("flight","Maldives","Maldives (Male)","per_person",300,A),
 ("flight","Iraq","Iraq (Baghdad)","per_person",650,A),("flight","Oman","Oman (Muscat)","per_person",300,A),
 ("flight","UAE","UAE (Dubai)","per_person",350,A),("flight","Saudi Arabia","Saudi Arabia (Riyadh)","per_person",450,A),
 ("flight","Uzbekistan","Uzbekistan (Tashkent)","per_person",500,A),("flight","Other","Other country","per_person",900,A),
 ("hotel","budget","Budget guesthouse near hospital","per_night",28,A),("hotel","standard","Standard 3-star hotel","per_night",60,A),
 ("hotel","premium","Premium 5-star hotel","per_night",150,A),("hotel","longstay","Serviced apartment for long recovery","per_night",45,A),
 ("transport","pickup","Airport pickup and drop-off","once",40,A),("transport","local","Local taxi, hospital visits","per_day",15,A),
 ("transport","intercity","One intercity transfer by road","once",120,A),
 ("service","diagnostics","Consultation and pre-treatment diagnostics","once",250,A),
 ("service","followup","Post-treatment online follow-ups","once",60,A),
 ("service","airport","Airport meet-and-assist","once",30,A),("service","interpreter","Interpreter","per_day",35,A),
 ("service","food","Meals suited to your diet","per_person_day",15,A),("service","sim","Local SIM help and data plan","once",15,"SIM rules for foreigners apply. "+A),
 ("service","equipment","Walker, wheelchair or medical equipment hire","once",80,A),
 ("service","coordinator","Care coordinator, admission help, visa guidance and emergency contact","once",0,"Included in this demo"),
 ("sightseeing","city","Accessible half-day city tour","per_person",35,"Only when your doctor clears you. "+A),
 ("sightseeing","culture","Cultural experience for companions","per_person",25,A),
]


def seed():
    if db.one("SELECT id FROM cities LIMIT 1"):
        return
    city = {c[0]: db.insert("cities", dict(zip(("slug","name","summary","sights"), c))) for c in CITIES}
    hosp = {}
    for slug,name,c,area,web,jci,depts in HOSPITALS:
        hosp[slug] = db.insert("hospitals", dict(slug=slug,name=name,city_id=city[c],area=area,website=web,jci=JCI[jci],
            departments=depts, facilities="Inpatient wards|Intensive care|Diagnostics and imaging|Pharmacy|Emergency care",
            intl_services="Ask the hospital's international desk about: visa invitation letter, interpreters, airport transfer",
            summary=f"{name} in {area}. Confirm departments, facilities and services directly with the hospital."))
    treat = {}
    for slug,name,dept,low,src,us,th,tr,sg,hd,stay,rec,summ,when,opts in T:
        source, url = {
            "max": ("Max Healthcare published 'onwards' price; upper figure is our planning assumption (x1.6)", MAX_URL),
            "max2": ("Max Healthcare published per-eye price, doubled; upper figure is our assumption (x1.6)", MAX_URL),
            "mt": ("MedicalTourism.com average (2021 prices); upper figure is our assumption (x1.6)", MT_URL)}[src]
        treat[slug] = db.insert("treatments", dict(slug=slug,name=name,department=dept,summary=summ,when_needed=when,
            options_text=opts,faqs=FAQ,hospital_days=hd,stay_days=stay,recovery=rec,cost_low=low,cost_high=round(low*1.6),
            cost_source=source,cost_url=url,us_cost=us,th_cost=th,tr_cost=tr,sg_cost=sg))
    # Hospital-specific prices: only where the hospital group itself publishes them.
    for slug,_,dept,low,src,*_rest in T:
        if src.startswith("max") and dept in ("Cardiology","Orthopedics","Oncology","Neurology","Transplant","Gastroenterology","Spine","Ophthalmology"):
            db.insert("hospital_prices", dict(hospital_id=hosp["max-saket"], treatment_id=treat[slug], cost_low=low,
                cost_high=round(low*1.6), source="Max Healthcare group 'onwards' price (upper figure assumed)", source_url=MAX_URL))
    for slug,name,h,dept,title,q,years,note,exp,url in DOCTORS:
        db.insert("doctors", dict(slug=slug,name=name,hospital_id=hosp[h],department=dept,title=title,qualifications=q,
            experience_years=years or None,experience_note=note,languages="",expertise=exp,source_url=url))
    for cat,code,name,unit,price,note in OPTIONS:
        db.insert("options", dict(category=cat,code=code,name=name,unit=unit,price=price,note=note,active=1))
