import { FileSpreadsheet, ChartNoAxesCombined, ChartPie, ScanSearch } from 'lucide-react';
const icons = { 'Microsoft Excel': FileSpreadsheet, Excel: FileSpreadsheet, 'Power BI': ChartNoAxesCombined, Tableau: ChartPie, 'Data Analysis': ScanSearch };
export default function SkillPill({ name, level, tools }) {
  const Icon = icons[name] || ScanSearch;
  return <article className="skill-card"><div className="skill-card-top"><span className="skill-icon"><Icon size={20} /></span><span className="skill-level">{level}</span></div><h3>{name}</h3><p>{tools}</p></article>;
}
