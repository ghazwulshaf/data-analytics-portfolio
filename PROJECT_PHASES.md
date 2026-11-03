# Project phase tracker

Status reconstructed from the existing project checkpoints and continuation notes.
The phases below follow that recorded scope: preserve legacy content while
finishing the additive catalog and dynamic project-content workflow.

| Phase | Scope | Status | Acceptance / verification |
|---|---|---|---|
| 0 | Audit existing app and establish baseline | Complete | Existing React, FastAPI, SQLite, admin, and translation flows were retained. |
| 1 | Add catalog and dynamic-content schema safely | Complete | Additive tables and guarded upgrades preserve legacy project rows. |
| 2 | Expose admin CRUD and project/catalog relations | Complete | Admin API covers catalogs, assignments, sections, blocks, and resources. |
| 3 | Expose published content through the public API and pages | Complete | Public payload filters unpublished content; detail pages render catalog metadata and dynamic sections. |
| 4 | Complete admin authoring for dynamic project content | Complete | Project editor can create, edit, publish, and delete sections, blocks, and resources. |
| 5 | Make catalog metadata discoverable from the project explorer | Complete | Project listing displays taxonomy and filters by catalog category and specialization. |
| 6 | Regression validation and user documentation | Complete | All 9 backend tests pass, frontend production build succeeds, and README usage notes are updated. |
| 7 | Match dynamic content editor options to public rendering | Complete | Wide/two-column layouts and rich-text/text/callout block presentation are rendered and documented. |
| 8 | Verify dynamic rendering refinements | Complete | Backend suite and production build pass; project detail browser smoke check has no page errors. |
| 9 | Complete project explorer catalog filters | Complete | Technology and methodology filters added; regression tests verify category, specialization, technology, and methodology in published project payloads. |
| 10 | Verify complete catalog explorer integration | Complete | Backend suite/build pass; two-project browser fixture confirmed technology, methodology, category, specialization, and combined filters return expected entries. |
| 11 | Verify dynamic public content rendering and sanitization | Complete | Browser fixture confirmed default/wide/two-column layouts, text/rich-text/callout output, and removal of script tags, unsafe attributes, and javascript: links. |
| 12 | Cover dynamic-content CRUD lifecycle regressions | Complete | Backend tests verify section/resource updates, draft visibility, and deletion of blocks, resources, and parent sections from admin/public responses. |
| 13 | Validate responsive project filters | Complete | Auto-fit filter grid validated at mobile, tablet, and desktop widths; filter panel itself does not overflow. |
| 14 | Localize public catalog and resource labels | Complete | Project detail labels for specializations, methodologies, and resources now follow Indonesian/English locale resources. |
| 15 | Verify English project explorer filters | Complete | English labels and each individual catalog filter work; a valid four-filter intersection selects the expected fixture and a conflicting intersection returns no results, without browser errors. |
| 16 | Localize default CMS page content | Complete | Built-in pages now have Indonesian and English seed translations; startup updates only unchanged legacy defaults, with regression coverage preserving custom page content. |

## Latest verification

- Backend: `backend\.venv\Scripts\python.exe -m pytest -q`
- Result: `9 passed`
- Dynamic-content lifecycle regression covers update, publish visibility, delete, and section cascade behavior.
- Catalog regression verifies published project metadata for category, specialization, technology, and methodology. It also exposed and fixed a backend schema name collision affecting methodology creation.
- Frontend: `npm run build`
- Result: Vite production build succeeded.
- Browser smoke check: local `/id/projects` loads 3 project entries with no page errors.
- Catalog filter controls are conditional on published projects having the corresponding relations; browser smoke data currently has no assigned catalog entries.
- Browser fixture check: technology, methodology, and category each select the matching project; applying an incompatible specialization yields zero results. No page errors.
- Project detail smoke check: `/id/projects/sales-performance` loads the case study with no page errors.
- Dynamic content browser fixture: layout variants and callout render; unsafe HTML is stripped; no page errors.
- Responsive fixture: project filters render as one column at 320/375px, two at tablet width, and multiple columns on desktop; the filter panel stays inside the 320px viewport. At 320px, document `scrollWidth` equals `innerWidth` (320px), so there is no horizontal page overflow; the smaller `clientWidth` (305px) reflects the classic scrollbar gutter.
- Project detail browser check verified the labels display as `SPESIALISASI`, `METODOLOGI`, `SUMBER DAYA` in Indonesian and `SPECIALIZATIONS`, `METHODOLOGIES`, `RESOURCES` in English.
- English project explorer fixture verified `Portfolio category`, `Specialization`, `Technology`, and `Methodology` each filter to the expected project; no page errors.
- Combined English filter fixture verified category + specialization + technology + methodology selects only the matching project; changing one filter to a conflicting value shows the empty-state message; no page errors.
- Public-route smoke test exposed seeded CMS titles displayed in English on Indonesian routes. Default page titles, subtitles, and body copy now have complete Indonesian/English content; exact legacy defaults are upgraded without overwriting customized pages. Regression test added.

## Remaining scope

No production deployment was requested or performed. Existing README setup,
configuration, backup, and maintenance guidance remains the operational guide.
