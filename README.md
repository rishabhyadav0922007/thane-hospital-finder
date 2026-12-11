# Thane Hospital Finder

Describe your symptoms and find nearby hospitals in Thane district that have the facilities you need.

> **Work in progress.** This is a learning and prototype project. It is **not** medical advice.

---

## Important disclaimer

- This app does **not** give a diagnosis and is **not** a substitute for a doctor.
- In an emergency, call **108** (ambulance) or go to the nearest hospital immediately.
- The hospital services data (ICU, cath lab, MRI, etc.) is a **draft** collected from third-party listing websites. It is **not verified**. Always call the hospital to confirm before travelling.
- "Unknown" in the results means the information is missing. It does **not** mean "No".

---

## The problem

When a patient reaches a hospital that cannot treat their condition, the hospital refers them somewhere else. That wasted time can be dangerous. Patients and families often do not know:

- which hospital treats which condition,
- whether the required machine or unit (ICU, cath lab, CT scan, dialysis) exists there,
- which suitable hospital is closest.

## The idea

Let the patient find out **before** travelling:

1. Type the symptoms.
2. The app suggests the likely condition and whether it may be an emergency.
3. The app lists nearby hospitals that have the required facilities, sorted by distance.
4. Hospitals whose facilities are not known are shown separately with a "call to confirm" label.

---

## How it works

1. **Symptoms in.** The user types symptoms in the Streamlit app and picks an area of Thane.
2. **Retrieval (RAG).** The symptoms are embedded and matched against a small knowledge base in `docs/` stored in a Chroma vector database.
3. **LLM step.** The retrieved text and the symptoms are sent to an LLM. It must pick **one condition from a fixed list** (`disease_mapping.csv`) and say whether it looks like an emergency. If nothing fits, it returns `null`.
4. **Requirements lookup.** The chosen condition is looked up in `disease_mapping.csv` to get the required specialty and equipment (for example, Heart attack needs an ICU and a cath lab).
5. **Hospital search.** Hospitals are filtered by the required facilities and ranked by distance from the selected area using the Haversine formula.
6. **Results.** The UI shows:
   - **Confirmed facilities:** every required facility is marked "Yes".
   - **Call to confirm:** at least one required facility is unknown and none is marked "No".
   - Hospitals with a required facility marked "No" are left out.
   - A map of the hospitals and the disclaimer.

---

## Tech stack

| Part | Tools |
|---|---|
| Data cleaning | Python, pandas, numpy, Jupyter Notebook |
| Geocoding | Nominatim (geopy) and Geoapify API |
| RAG | LangChain, Chroma, `sentence-transformers` (`all-MiniLM-L6-v2`) |
| LLM | `openai/gpt-4o-mini` through OpenRouter |
| Backend | FastAPI, Uvicorn |
| Frontend | Streamlit |

---

## Project structure

| File | Purpose |
|---|---|
| `app.py` | Streamlit user interface (styling, input, result cards, map) |
| `main.py` | FastAPI backend with the API endpoints |
| `rag.py` | Builds the Chroma database and suggests a condition from symptoms |
| `search.py` | Finds and ranks hospitals for a condition and a location |
| `data_cleaner.ipynb` | The full data cleaning and geocoding notebook |
| `thane_hospital_clean.csv` | Cleaned Thane hospital list (name, address, pincode, coordinates) |
| `thane_hospitals_final.csv` | Cleaned list merged with the services data. This is what the backend reads |
| `hospital_services_draft.csv` | Draft facilities data for a few large hospitals (unverified) |
| `hospital_services_template.csv` | Empty template for adding more hospital facilities |
| `disease_mapping.csv` | 16 conditions with the required specialty, equipment and emergency flag |
| `docs/` | Text files used as the RAG knowledge base |
| `.env.example` | Shows which environment variables are needed |

---

## Data

### Hospital directory
- Started from a public hospital directory CSV for India (**add the source link here**).
- Filtered to **Thane district**, which gave **725 hospitals**.
- Kept only useful columns: name, address, pincode and coordinates.

### Cleaning steps
- Replaced fake values such as `0` with real missing values (NaN).
- Cleaned text (spaces, casing) and filtered by district.
- Removed duplicates and columns that were almost empty.
- Split `Location_Coordinates` into numeric `lat` and `log` columns.

### Coordinates
- Only about 30% of hospitals had coordinates in the original data.
- The missing ones were filled using **Nominatim** and then **Geoapify**, searching by hospital name and address first and by pincode last.
- Coordinates far outside the area, or far from other hospitals with the same pincode, were treated as wrong and removed.
- Each row gets a `coord_quality` label:
  - `exact`: a unique coordinate for this hospital.
  - `approximate`: the same coordinate is shared by many hospitals (usually a pincode or area centre).
  - `missing`: no coordinate.
- **Only `exact` hospitals are used for distance ranking.**

### Services data (facilities)
- The directory had almost no facility data (more than 99% empty).
- `hospital_services_draft.csv` covers only a handful of large hospitals. It was collected from third-party listing websites and is **unverified**.
- Hospitals without data get "Unknown" in every facility column.

### Disease mapping
- `disease_mapping.csv` has 16 common conditions (heart attack, stroke, fracture, kidney failure, etc.).
- Each has the required specialty, required equipment and whether it is usually an emergency.
- This was prepared from general medical knowledge and **should be reviewed by a doctor**.

---

## Setup

Python 3.9 or newer is recommended.

```bash
# 1. Clone the repository
git clone https://github.com/rishabhyadav0922007/thane-hospital-finder.git
cd thane-hospital-finder

# 2. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# 3. Install the packages
pip install fastapi uvicorn streamlit requests pandas numpy python-dotenv \
            langchain-openai langchain-community langchain-text-splitters \
            langchain-chroma langchain-huggingface sentence-transformers
```

### API key
Create a `.env` file in the project folder (you can copy `.env.example`):

```
OPENROUTER_API_KEY=your_key_here
```

Never commit your `.env` file. It is already listed in `.gitignore`.

### Build the knowledge base (one time)
Add `.txt` files to `docs/`, then run:

```bash
python rag.py
```

This reads `docs/`, creates the `chroma_db/` folder and prints a sample result. Run it again only after you change the files in `docs/` (delete the old `chroma_db/` folder first to avoid duplicates).

---

## Run the app

Use two terminals. Activate the virtual environment in both.

**Terminal 1: backend**
```bash
python -m uvicorn main:app --reload
```

**Terminal 2: user interface**
```bash
streamlit run app.py
```

Open `http://localhost:8501` in your browser. API documentation is available at `http://127.0.0.1:8000/docs`.

---

## API endpoints

| Endpoint | Parameters | What it does |
|---|---|---|
| `GET /suggest` | `symptoms` | Returns the suggested condition, an emergency flag and the disclaimer |
| `GET /search` | `disease`, `lat`, `log` | Returns hospitals for a condition near a location |
| `GET /find` | `symptoms`, `lat`, `log` | Does both steps in one call (used by the UI) |

Note: longitude is called `log` in this project.

Example:

```
http://127.0.0.1:8000/find?symptoms=chest pain and breathlessness&lat=19.2&log=72.97
```

The response contains `disease`, `emergency`, `disclaimer` and `hospital`. Inside `hospital` there are `specialty`, `emergency`, `confirmed` and `call_to_confirm`.

---

## Known limitations

- Facilities data exists for only a few hospitals, so most results will appear under "Call to confirm".
- The knowledge base in `docs/` is small, so many symptoms may not match any condition.
- The embedding model is English-only. Hinglish or Hindi symptoms may retrieve poor matches.
- Only 16 conditions are supported.
- Only `exact` hospitals are ranked by distance. Many hospitals are still `approximate` or `missing`.
- The user picks an area from a short list instead of sharing a live location.
- LLM output can be wrong. The app only suggests a condition and never diagnoses.

---

## Roadmap

- [ ] Add reliable red-flag keyword checks (chest pain, unconsciousness, heavy bleeding) that always trigger the emergency alert.
- [ ] Expand the knowledge base using trusted sources (WHO, government health sites) and cite them in the results.
- [ ] Verify hospital facilities by phone or official websites and add 20 to 30 more hospitals.
- [ ] Add more conditions to `disease_mapping.csv` after review by a doctor.
- [ ] Use a multilingual embedding model and support Hindi and Marathi.
- [ ] Use the user's live location.
- [ ] Add hospital phone numbers and ambulance numbers.
- [ ] Let hospital staff update their own facility status.

---

## Author

Built by **Rishabh** as a hands-on project to learn data cleaning, RAG, FastAPI and Streamlit.
