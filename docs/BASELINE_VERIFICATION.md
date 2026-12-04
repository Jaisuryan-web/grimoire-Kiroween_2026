**# GRIMOIRE - Baseline Verification**



**\*\*Date:\*\* December 3, 2026**



**## Development Environment**



**- Operating System: Windows**

**- Python: 3.12.10**

**- Node.js: 22.14.0**

**- npm: 10.9.2**

**- Git: 2.47.0**

**- Local AI: Ollama Llama 3.1 8B configured**

**- Cloud AI: Groq GPT-OSS 120B**

**- Backend: FastAPI**

**- Frontend: React and Vite**



**## Verification Results**



**| Component | Status |**

**|---|---|**

**| Backend startup | Passed |**

**| Frontend startup | Passed |**

**| Frontend production build | Passed |**

**| Backend automated tests | 36/36 passed |**

**| Replay execution | Passed |**

**| Groq live inference | Passed |**

**| Ledger integrity verification | Passed |**



**## Requirement Coverage**



**| Specification | Replay | Groq Live |**

**|---|---|---|**

**| Authentication | 4/4 | 4/4 |**

**| File upload | 2/3 | 2/3 |**



**Authentication live coverage improved from 1/4 to 4/4 after increasing the local agent execution limit.**



**The authentication demonstration includes a disclosed LegacyAgent test fixture.**



**## Identified Limitations**



**- Incomplete upload requirement coverage.**

**- Repeated ARC-002 rule violations.**

**- Insufficient recovery after repeated proposal rejection.**

**- Misleading session completion status.**

**- Complex dashboard interface.**

**- Two high-severity development dependency vulnerabilities.**

**- MCP integration requires verification.**

**- Production deployment is pending.**



**## Next Development Milestone**



**Implement bounded architectural recovery, improve requirement tracking, strengthen verification sequencing and accurately report session completion.**



**## Verification Disclaimer**



**These results represent local functional testing, not a formal performance benchmark or proof of software security.**

