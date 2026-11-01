import json
from sqlalchemy.orm import Session
from .models import AdminUser, SiteProfile, Skill, Portfolio, Project, PageContent, SiteSetting
from .security import hash_password
from .config import settings

DEFAULT_PROJECTS = [
 {"slug":"sales-performance","title":"Sales Performance Analysis","category":"Power BI","year":"2026","project_type":"Business Intelligence","summary":"Menganalisis tren penjualan, kontribusi produk, dan performa wilayah untuk menemukan area pertumbuhan.","problem":"Tim bisnis membutuhkan ringkasan performa penjualan yang konsisten dan mudah dieksplorasi.","approach":["Membersihkan dan menyiapkan data transaksi.","Membuat model data dan measure DAX untuk KPI utama.","Menyusun dashboard interaktif untuk tren, produk, dan wilayah."],"outcome":"Dashboard menyatukan indikator utama dalam satu tampilan dan membantu pengguna menelusuri faktor di balik perubahan performa.","tools":["Power BI","Power Query","DAX"],"metric":"Sales · Growth · Margin","tone":"blue","featured":True},
 {"slug":"excel-reporting-automation","title":"Excel Reporting Automation","category":"Excel","year":"2026","project_type":"Spreadsheet Engineering","summary":"Membangun alur pelaporan yang lebih terstruktur dengan formula dinamis dan otomasi pengolahan data.","problem":"Proses pelaporan berulang membutuhkan banyak langkah manual dan rentan terhadap inkonsistensi.","approach":["Menyusun struktur data dan tabel referensi.","Menggunakan LET, LAMBDA, MAP, dan dynamic arrays.","Membuat output laporan yang konsisten dan mudah dipelihara."],"outcome":"Template membantu mengurangi pekerjaan repetitif dan membuat logika perhitungan lebih mudah digunakan kembali.","tools":["Excel 365","Power Query","LAMBDA"],"metric":"Automation · Reusability","tone":"green","featured":True},
 {"slug":"customer-insight-explorer","title":"Customer Insight Explorer","category":"Tableau","year":"2025","project_type":"Exploratory Analysis","summary":"Mengeksplorasi pola pelanggan dan menyajikan temuan melalui visualisasi interaktif.","problem":"Stakeholder membutuhkan cara cepat untuk memahami segmen pelanggan dan pola perilakunya.","approach":["Melakukan exploratory data analysis.","Menyusun calculated fields dan segmentasi.","Membuat dashboard dengan filter dan highlight yang relevan."],"outcome":"Visualisasi menyajikan pola pelanggan secara ringkas dan memberi ruang eksplorasi mandiri.","tools":["Tableau","Data Cleaning","EDA"],"metric":"Customer · Segment · Trend","tone":"orange","featured":False}
]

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
    if db.query(Project).count()==0:
        for i,p in enumerate(DEFAULT_PROJECTS):
            item=Project(sort_order=i,**{k:v for k,v in p.items() if k not in ["approach","tools"]})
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
    if db.query(PageContent).count()==0:
        for slug,title,subtitle,body in [
            ("home","Turning data into decisions.","Ringkasan portfolio data analyst.","Saya bekerja di persimpangan data, desain, dan pengambilan keputusan — mengubah spreadsheet dan dataset menjadi gambaran yang lebih jelas tentang hal yang penting."),
            ("about","Curious mind. Analytical eye.","Tentang saya dan cara kerja.","Profil, prinsip kerja, dan tools yang dikuasai."),
            ("portfolio","Selected work. Measured impact.","Kumpulan karya dan dashboard.","Pilih karya berdasarkan tools yang digunakan."),
            ("projects","Behind every chart, a question.","Studi kasus analisis data.","Konteks masalah, pendekatan, dan hasil proyek."),
            ("contact","Let's talk about data.","Hubungi saya untuk kolaborasi.","Kirim pesan melalui formulir kontak.")]:
            db.add(PageContent(slug=slug,title=title,subtitle=subtitle,body=body))
    if db.query(SiteSetting).count()==0:
        db.add_all([SiteSetting(key="site_title",value="Data Analyst Portfolio"),SiteSetting(key="hero_kicker",value="DATA ANALYST · VISUAL STORYTELLER"),SiteSetting(key="show_availability",value="true")])
    db.commit()
