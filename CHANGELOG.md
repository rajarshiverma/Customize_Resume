# Changelog

All notable changes to this project will be documented in this file.

## [1.0.0] - 2026-03-11

### Added
- ✨ **LLM-Based Resume Parsing** - Parse any LaTeX template using Gemini AI
- ✨ **Automated Resume Customization** - AI-powered content selection
- ✨ **Job Discovery System** - Scrape RemoteOK and career pages
- ✨ **Semantic Matching** - Calculate job-profile fit (0-100%)
- ✨ **Semi-Automatic Generation** - Auto-generate for ≥85% matches
- ✨ **PDF Compilation** - Automatic LaTeX to PDF conversion
- ✨ **Smart File Naming** - YourName_1.pdf, YourName_2.pdf format
- ✨ **Resume Tracking** - Track which resume sent to which company
- ✨ **Application History** - SQLite database for all jobs

### Changed
- 🔄 **Migrated to google-genai** - Updated from deprecated package
- 🔄 **Removed deprecation warnings** - Clean console output

### Technical Details
- **AI Provider:** Google Gemini (gemini-2.5-flash)
- **Semantic Matching:** sentence-transformers (all-MiniLM-L6-v2)
- **Job Sources:** RemoteOK API, AI-powered scraping
- **Storage:** SQLite + JSON files
- **Cost:** ~$0.02 per resume, ~$0.40/month typical use

---

## Development Timeline

### Phase 1: Core Resume System (Completed)
- Resume parsing with LLM
- Master resume JSON structure
- LaTeX generation with template preservation
- Basic customization logic

### Phase 2: Enhanced Features (Completed)
- PDF compilation
- Resume tracker
- Smart naming convention
- Match scoring

### Phase 3: Job Discovery (Completed)
- RemoteOK scraper
- Agentic career page scraper
- Semantic job matcher
- Job database storage
- Semi-automatic resume generation

### Phase 4: Polish & Migration (Completed)
- Migrated to google-genai package
- Consolidated documentation
- Created architecture guide
- Bug fixes and improvements

---

## Known Issues

- Company career pages with heavy JavaScript may not scrape well
- Match scores tend to be conservative (good for avoiding false positives)
- LaTeX installation required for PDF generation (or use Overleaf)

---

## Upcoming Features (Roadmap)

### v1.1.0 (Planned)
- [ ] Web interface for easier use
- [ ] Cover letter generation
- [ ] Email notifications for new jobs

### v1.2.0 (Planned)
- [ ] LinkedIn profile optimization
- [ ] Multiple resume versions
- [ ] Interview preparation assistant

### v2.0.0 (Future)
- [ ] Multi-format support (Word, PDF input)
- [ ] Auto-apply to jobs
- [ ] Analytics dashboard

---

**Current Version:** 1.0.0  
**Last Updated:** 2026-03-11
