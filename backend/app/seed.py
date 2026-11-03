import json
from sqlalchemy.orm import Session
from .models import AdminUser, SiteProfile, Skill, Portfolio, Project, PageContent, PageTranslation, SiteSetting, Experience
from .security import hash_password
from .config import settings

DEFAULT_PROJECTS = [
 {"slug":"sales-performance","title":"Sales Performance Analysis","category":"Power BI","year":"2026","project_type":"Business Intelligence","summary":"Menganalisis tren penjualan, kontribusi produk, dan performa wilayah untuk menemukan area pertumbuhan.","problem":"Tim bisnis membutuhkan ringkasan performa penjualan yang konsisten dan mudah dieksplorasi.","approach":["Membersihkan dan menyiapkan data transaksi.","Membuat model data dan measure DAX untuk KPI utama.","Menyusun dashboard interaktif untuk tren, produk, dan wilayah."],"outcome":"Dashboard menyatukan indikator utama dalam satu tampilan dan membantu pengguna menelusuri faktor di balik perubahan performa.","tools":["Power BI","Power Query","DAX"],"metric":"Sales · Growth · Margin","tone":"blue","featured":True},
 {"slug":"excel-reporting-automation","title":"Excel Reporting Automation","category":"Excel","year":"2026","project_type":"Spreadsheet Engineering","summary":"Membangun alur pelaporan yang lebih terstruktur dengan formula dinamis dan otomasi pengolahan data.","problem":"Proses pelaporan berulang membutuhkan banyak langkah manual dan rentan terhadap inkonsistensi.","approach":["Menyusun struktur data dan tabel referensi.","Menggunakan LET, LAMBDA, MAP, dan dynamic arrays.","Membuat output laporan yang konsisten dan mudah dipelihara."],"outcome":"Template membantu mengurangi pekerjaan repetitif dan membuat logika perhitungan lebih mudah digunakan kembali.","tools":["Excel 365","Power Query","LAMBDA"],"metric":"Automation · Reusability","tone":"green","featured":True},
 {"slug":"customer-insight-explorer","title":"Customer Insight Explorer","category":"Tableau","year":"2025","project_type":"Exploratory Analysis","summary":"Mengeksplorasi pola pelanggan dan menyajikan temuan melalui visualisasi interaktif.","problem":"Stakeholder membutuhkan cara cepat untuk memahami segmen pelanggan dan pola perilakunya.","approach":["Melakukan exploratory data analysis.","Menyusun calculated fields dan segmentasi.","Membuat dashboard dengan filter dan highlight yang relevan."],"outcome":"Visualisasi menyajikan pola pelanggan secara ringkas dan memberi ruang eksplorasi mandiri.","tools":["Tableau","Data Cleaning","EDA"],"metric":"Customer · Segment · Trend","tone":"orange","featured":False}
]

DEFAULT_PAGES = {
    "home": {
        "id": ("Mengubah data menjadi keputusan.", "Ringkasan portfolio data analyst.", "Saya bekerja di persimpangan data, desain, dan pengambilan keputusan — mengubah spreadsheet dan dataset menjadi gambaran yang lebih jelas tentang hal yang penting."),
        "en": ("Turning data into decisions.", "Data analyst portfolio overview.", "I work at the intersection of data, design, and decision-making — turning spreadsheets and datasets into a clearer picture of what matters."),
        "legacy": ("Turning data into decisions.", "Ringkasan portfolio data analyst.", "Saya bekerja di persimpangan data, desain, dan pengambilan keputusan — mengubah spreadsheet dan dataset menjadi gambaran yang lebih jelas tentang hal yang penting."),
    },
    "about": {
        "id": ("Pikiran ingin tahu. Pandangan analitis.", "Tentang saya dan cara kerja.", "Profil, prinsip kerja, dan tools yang dikuasai."),
        "en": ("Curious mind. Analytical eye.", "About me and how I work.", "My profile, working principles, and analytical toolkit."),
        "legacy": ("Curious mind. Analytical eye.", "Tentang saya dan cara kerja.", "Profil, prinsip kerja, dan tools yang dikuasai."),
    },
    "portfolio": {
        "id": ("Karya pilihan. Dampak terukur.", "Kumpulan karya dan dashboard.", "Jelajahi portofolio proyek dan dashboard."),
        "en": ("Selected work. Measured impact.", "A collection of projects and dashboards.", "Explore the project portfolio and dashboards."),
        "legacy": ("Selected work. Measured impact.", "Kumpulan karya dan dashboard.", "Pilih karya berdasarkan tools yang digunakan."),
    },
    "projects": {
        "id": ("Di balik setiap grafik, ada pertanyaan.", "Studi kasus analisis data.", "Konteks masalah, pendekatan, dan hasil proyek."),
        "en": ("Behind every chart, a question.", "Data analysis case studies.", "Project context, analytical approach, and outcomes."),
        "legacy": ("Behind every chart, a question.", "Studi kasus analisis data.", "Konteks masalah, pendekatan, dan hasil proyek."),
    },
    "contact": {
        "id": ("Mari bicara tentang data.", "Hubungi saya untuk kolaborasi.", "Kirim pesan melalui formulir kontak."),
        "en": ("Let's talk about data.", "Get in touch to discuss a collaboration.", "Send a message using the contact form."),
        "legacy": ("Let's talk about data.", "Hubungi saya untuk kolaborasi.", "Kirim pesan melalui formulir kontak."),
    },
}


def seed_default_pages(db: Session) -> None:
    if db.query(PageContent).count() == 0:
        for slug, translations in DEFAULT_PAGES.items():
            title, subtitle, body = translations["id"]
            db.add(PageContent(slug=slug, title=title, subtitle=subtitle, body=body))
        db.flush()

    for page in db.query(PageContent).all():
        defaults = DEFAULT_PAGES.get(page.slug)
        if not defaults:
            continue
        current = (page.title, page.subtitle, page.body)
        if current == defaults["legacy"]:
            page.title, page.subtitle, page.body = defaults["id"]
            current = defaults["id"]
        if current != defaults["id"]:
            continue

        for language in ("id", "en"):
            title, subtitle, body = defaults[language]
            row = db.query(PageTranslation).filter(
                PageTranslation.page_id == page.id,
                PageTranslation.language_code == language,
            ).first()
            if not row:
                db.add(PageTranslation(
                    page_id=page.id,
                    language_code=language,
                    content={"title": title, "subtitle": subtitle, "body": body},
                ))
            elif language == "id" and all(
                row.content.get(key) == value
                for key, value in zip(("title", "subtitle", "body"), defaults["legacy"])
            ):
                row.content = {"title": title, "subtitle": subtitle, "body": body}


def seed_database(db:Session):
    if not db.query(AdminUser).filter(AdminUser.username==settings.admin_username).first():
        db.add(AdminUser(username=settings.admin_username,password_hash=hash_password(settings.admin_password)))
    if not db.query(SiteProfile).first():
        db.add(SiteProfile(id=1,name="Nama Anda",role="Data Analyst",location="Indonesia",email="hello@example.com",intro="Mengubah data yang kompleks menjadi insight yang jelas, visual, dan dapat ditindaklanjuti.",about="Saya adalah data analyst yang tertarik pada proses mengolah data mentah menjadi informasi yang membantu pengambilan keputusan. Saya menggabungkan analytical thinking, data visualization, dan business understanding untuk menjawab pertanyaan yang tepat."))
    if db.query(Skill).count()==0:
        for i,(name,level,tools) in enumerate([
            ("Microsoft Excel","Advanced","Power Query · PivotTable · Dynamic Array · LAMBDA"),
            ("Power BI","Intermediate","Power Query · Data Modeling · DAX · Dashboard"),
            ("Tableau","Intermediate","Calculated Fields · Dashboard · Storytelling"),
            ("Data Analysis","Core","Data Cleaning · EDA · KPI · Reporting")]):
            db.add(Skill(name=name,level=level,tools=tools,sort_order=i))
    sample_experiences = [
            {"kind":"work","title":"Data Analyst Intern","organization":"Contoh Perusahaan 1","location":"Indonesia","start_date":"Jan 2024","end_date":"Jun 2024","description":"Contoh data pengalaman kerja. Ganti dengan tanggung jawab dan pencapaian Anda.","sort_order":0,"is_visible":False},
            {"kind":"work","title":"Business Intelligence Analyst","organization":"Contoh Perusahaan 2","location":"Indonesia","start_date":"Jul 2024","end_date":"Des 2024","description":"Contoh data pengalaman kerja. Ganti dengan tanggung jawab dan pencapaian Anda.","sort_order":1,"is_visible":False},
            {"kind":"organization","title":"Koordinator Divisi Data","organization":"Contoh Organisasi 1","location":"Indonesia","start_date":"Jan 2023","end_date":"Des 2023","description":"Contoh data pengalaman organisasi. Ganti dengan peran dan kontribusi Anda.","sort_order":0,"is_visible":False},
            {"kind":"organization","title":"Anggota Tim Riset","organization":"Contoh Organisasi 2","location":"Indonesia","start_date":"Feb 2022","end_date":"Nov 2022","description":"Contoh data pengalaman organisasi. Ganti dengan peran dan kontribusi Anda.","sort_order":1,"is_visible":False},
    ]
    for kind in ("work", "organization"):
        existing_count = db.query(Experience).filter(Experience.kind == kind).count()
        missing_count = max(0, 2 - existing_count)
        examples = [item for item in sample_experiences if item["kind"] == kind]
        db.add_all(Experience(**item) for item in examples[:missing_count])
    if db.query(Project).count()==0:
        for i,p in enumerate(DEFAULT_PROJECTS):
            item=Project(sort_order=i,is_published=False,**{k:v for k,v in p.items() if k not in ["approach","tools"]})
            item.approach_json=json.dumps(p["approach"],ensure_ascii=False); item.tools_json=json.dumps(p["tools"],ensure_ascii=False)
            db.add(item)
        db.flush()
    if db.query(Portfolio).count()==0:
        for project in db.query(Project).order_by(Project.sort_order,Project.id).all():
            portfolio=Portfolio(
                slug=project.slug, title=project.title, category=project.category, year=project.year,
                project_type=project.project_type, summary=project.summary, detail_html=project.detail_html,
                problem=project.problem, approach_json=project.approach_json, outcome=project.outcome,
                tools_json=project.tools_json, metric=project.metric, tone=project.tone,
                cover_image=project.cover_image, featured=project.featured,
                is_published=project.is_published, sort_order=project.sort_order,
            )
            db.add(portfolio)
            project.portfolio=portfolio
    seed_default_pages(db)
    if db.query(SiteSetting).count()==0:
        db.add_all([SiteSetting(key="site_title",value="Data Analyst Portfolio"),SiteSetting(key="hero_kicker",value="DATA ANALYST · VISUAL STORYTELLER"),SiteSetting(key="show_availability",value="true")])
    db.commit()
