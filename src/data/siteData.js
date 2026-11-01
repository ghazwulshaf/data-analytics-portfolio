export const profile = {
  name: 'Nama Anda',
  role: 'Data Analyst',
  location: 'Indonesia',
  email: 'hello@example.com',
  intro: 'Mengubah data yang kompleks menjadi insight yang jelas, visual, dan dapat ditindaklanjuti.',
  about: 'Saya adalah data analyst yang tertarik pada proses mengolah data mentah menjadi informasi yang membantu pengambilan keputusan. Saya menggabungkan analytical thinking, data visualization, dan business understanding untuk menjawab pertanyaan yang tepat.',
};

export const skills = [
  { name: 'Microsoft Excel', level: 'Advanced', tools: 'Power Query · PivotTable · Dynamic Array · LAMBDA' },
  { name: 'Power BI', level: 'Intermediate', tools: 'Power Query · Data Modeling · DAX · Dashboard' },
  { name: 'Tableau', level: 'Intermediate', tools: 'Calculated Fields · Dashboard · Storytelling' },
  { name: 'Data Analysis', level: 'Core', tools: 'Data Cleaning · EDA · KPI · Reporting' },
];

export const portfolios = [
  { id: 'portfolio-sales', slug: 'sales-performance', title: 'Sales Performance Analysis', category: 'Power BI', year: '2026', type: 'Business Intelligence', summary: 'Dashboard untuk membaca tren penjualan, kontribusi produk, dan performa wilayah.', detail_html: '', tools: ['Power BI', 'DAX'], metric: 'Sales · Growth · Margin', tone: 'blue', featured: true, projects: [] },
  { id: 'portfolio-automation', slug: 'excel-reporting-automation', title: 'Excel Reporting Automation', category: 'Excel', year: '2026', type: 'Spreadsheet Engineering', summary: 'Sistem pelaporan terstruktur dengan formula dinamis dan otomasi pengolahan data.', detail_html: '', tools: ['Excel 365', 'Power Query'], metric: 'Automation · Reusability', tone: 'green', featured: true, projects: [] },
  { id: 'portfolio-customer', slug: 'customer-insight-explorer', title: 'Customer Insight Explorer', category: 'Tableau', year: '2025', type: 'Exploratory Analysis', summary: 'Eksplorasi pola pelanggan yang disajikan melalui visualisasi interaktif.', detail_html: '', tools: ['Tableau', 'EDA'], metric: 'Customer · Segment · Trend', tone: 'orange', featured: false, projects: [] },
];

export const projects = [
  { id: 'sales-performance', title: 'Sales Performance Analysis', category: 'Power BI', year: '2026', type: 'Business Intelligence', summary: 'Menganalisis tren penjualan, kontribusi produk, dan performa wilayah untuk menemukan area pertumbuhan.', problem: 'Tim bisnis membutuhkan ringkasan performa penjualan yang konsisten dan mudah dieksplorasi.', approach: ['Membersihkan dan menyiapkan data transaksi.', 'Membuat model data dan measure DAX untuk KPI utama.', 'Menyusun dashboard interaktif untuk tren, produk, dan wilayah.'], outcome: 'Dashboard menyatukan indikator utama dalam satu tampilan dan membantu pengguna menelusuri faktor di balik perubahan performa.', tools: ['Power BI', 'Power Query', 'DAX'], metric: 'Sales · Growth · Margin', tone: 'blue' },
  { id: 'excel-automation', title: 'Excel Reporting Automation', category: 'Excel', year: '2026', type: 'Spreadsheet Engineering', summary: 'Membangun alur pelaporan yang lebih terstruktur dengan formula dinamis dan otomasi pengolahan data.', problem: 'Proses pelaporan berulang membutuhkan banyak langkah manual dan rentan terhadap inkonsistensi.', approach: ['Menyusun struktur data dan tabel referensi.', 'Menggunakan LET, LAMBDA, MAP, dan dynamic arrays.', 'Membuat output laporan yang konsisten dan mudah dipelihara.'], outcome: 'Template membantu mengurangi pekerjaan repetitif dan membuat logika perhitungan lebih mudah digunakan kembali.', tools: ['Excel 365', 'Power Query', 'LAMBDA'], metric: 'Automation · Reusability', tone: 'green' },
  { id: 'tableau-insight', title: 'Customer Insight Explorer', category: 'Tableau', year: '2025', type: 'Exploratory Analysis', summary: 'Mengeksplorasi pola pelanggan dan menyajikan temuan melalui visualisasi interaktif.', problem: 'Stakeholder membutuhkan cara cepat untuk memahami segmen pelanggan dan pola perilakunya.', approach: ['Melakukan exploratory data analysis.', 'Menyusun calculated fields dan segmentasi.', 'Membuat dashboard dengan filter dan highlight yang relevan.'], outcome: 'Visualisasi menyajikan pola pelanggan secara ringkas dan memberi ruang eksplorasi mandiri.', tools: ['Tableau', 'Data Cleaning', 'EDA'], metric: 'Customer · Segment · Trend', tone: 'orange' },
];

export const categories = ['All', 'Excel', 'Power BI', 'Tableau', 'Data Analysis'];
