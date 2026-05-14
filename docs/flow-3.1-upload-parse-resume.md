# Flow 3.1 — Upload & Parse Resume (Detailed Build Guide)

## What This Flow Replaces

| Python File | Function | What It Does |
|---|---|---|
| `app/api/routes/resume.py` | `upload_resume()` | Accepts PDF/DOCX file, validates format |
| `app/services/parser_service.py` | `parse_resume_file()` | Extracts text from PDF (PyMuPDF + OCR) or DOCX |
| `app/services/parser_service.py` | `extract_email()` | Regex extracts email from resume text |
| `app/services/llm_parser.py` | `_extract_skills_with_llm()` | GPT-4o-mini extracts skills from resume text |
| `app/services/resume_service.py` | `create_resume_record()` | Validates email uniqueness, saves to database |
| `app/repositories/resume_repo.py` | `create_resume()` | Inserts resume row into database |
| `app/services/proactive_service.py` | `auto_match_resume_to_jobs()` | Background: matches new resume against all jobs |

---

## Prerequisites

Before building this flow, make sure you have:

1. **Dataverse "Resumes" table** created (from Phase 1, Step 1.2)
2. **SharePoint "ResumeMatcherDocs" site** with "Resumes" document library (from Phase 2)
3. **Azure OpenAI resource** with `gpt-4o-mini` model deployed (from Phase 4)
4. **Power Automate Premium license** (needed for HTTP + AI Builder connectors)

---

## Step-by-Step Build Instructions

### STEP 1 — Create a New Cloud Flow

1. Open your browser and go to **https://make.powerautomate.com**
2. On the left sidebar, click **My flows**
3. Click **+ New flow** (top-left)
4. Select **Instant cloud flow**
5. In the dialog:
   - Flow name: `Upload and Parse Resume`
   - Under "Choose how to trigger this flow", select **Manually trigger a flow**
   - Click **Create**

You'll now see the flow editor with a single trigger block.

---

### STEP 2 — Configure the Trigger (Define Inputs)

This trigger defines the inputs that Copilot Studio will pass to the flow.

1. Click on the **Manually trigger a flow** block to expand it
2. Click **+ Add an input** — you need to add 3 inputs:

**Input 1 — Filename:**
- Click **+ Add an input** → Select **Text**
- In the label field, type: `filename`
- (No default value needed)

**Input 2 — File Content:**
- Click **+ Add an input** → Select **File**
- In the label field, type: `file_content`

**Input 3 — Email:**
- Click **+ Add an input** → Select **Text**
- In the label field, type: `email`

Your trigger should now show 3 inputs: `filename` (text), `file_content` (file), `email` (text).

---

### STEP 3 — Validate File Format (PDF or DOCX Only)

This replicates the check in `resume.py` line 55-59:
```python
if not file.filename.lower().endswith((".pdf", ".docx")):
    raise HTTPException(status_code=400, detail="Only PDF and DOCX files are supported")
```

1. Click **+ New step** (or the **+** below the trigger)
2. Search for **Condition** → Select **Condition** (Control)
3. Configure the condition:

**Left side (the value to check):**
- Click the left box → In the expression tab (fx), type:
```
toLower(triggerBody()?['text'])
```
- Click **OK**

**Actually, better approach — use two OR conditions:**

- Click the left box → Switch to **Expression** tab → Enter:
```
or(endsWith(toLower(triggerBody()?['text']), '.pdf'), endsWith(toLower(triggerBody()?['text']), '.docx'))
```
- Click **OK**
- Set the operator to: **is equal to**
- Right side: type `true`

**Alternative (simpler, use the AND/OR UI):**

3a. Instead, do it with the visual condition editor:
- Click **Add** (top right of condition) → **Add row**
- Configure Row 1:
  - Left: `filename` (from Dynamic content → trigger)
  - Operator: **ends with**
  - Right: `.pdf`
- Configure Row 2:
  - Left: `filename` (from Dynamic content → trigger)
  - Operator: **ends with**
  - Right: `.docx`
- Change the AND/OR toggle at the top to: **Or**

4. In the **If no** branch (file is NOT pdf/docx):
   - Click **Add an action** → Search for **Respond to a PowerApp or flow**
   - (Or use **Terminate** → Status: **Failed**, Message: "Only PDF and DOCX files are supported")
   - Click **Add an action** → Search **Terminate** → Select **Terminate**
   - Status: **Failed**
   - Code: `400`
   - Message: `Only PDF and DOCX files are supported`

5. In the **If yes** branch: this is where we continue building. All subsequent steps go inside this branch.

---

### STEP 4 — Validate Email is Not Empty

This replicates `resume_service.py` line 19-20:
```python
if not email:
    raise ValueError("Email not found in resume")
```

1. Inside the **If yes** branch, click **Add an action**
2. Search for **Condition** → Select **Condition**
3. Configure:
   - Left: `email` (from Dynamic content → trigger)
   - Operator: **is equal to**
   - Right: (leave empty — literally blank)
4. In the **If yes** branch (email IS empty):
   - Add **Terminate** action
   - Status: **Failed**
   - Code: `400`
   - Message: `Email is required. Please provide the candidate's email address.`
5. In the **If no** branch (email is NOT empty): continue building here

---

### STEP 5 — Check for Duplicate Email in Dataverse

This replicates `resume_service.py` line 23-25:
```python
existing_resume = get_resume_by_email(db, email)
if existing_resume:
    raise ValueError(f"Resume already exists for email '{email}'")
```

1. Inside the "email is not empty" branch, click **Add an action**
2. Search for **Dataverse** → Select **List rows**
3. Configure:
   - Table name: `Resumes` (select from dropdown)
   - Filter rows (OData filter): 
   ```
   cr_email eq '@{triggerBody()?['text_1']}'
   ```
   **Important**: The actual column name depends on your Dataverse table. It will look like `cr_xxx_email` where `cr_xxx` is your publisher prefix. To find it:
   - Click inside the "Filter rows" box
   - Click **See more** in Dynamic content
   - OR type the logical column name (check in Dataverse table settings → Columns → click Email → copy "Logical name")
   
   **Easier approach:**
   - Filter rows: Click the field → Switch to **Expression** tab → Type:
   ```
   cr_email eq '@{triggerBody()?['text_1']}'
   ```
   - Replace `cr_email` with your actual column logical name

4. Click **+ New step** → Add another **Condition**
5. Configure:
   - Left: Click **Expression** tab → Type:
   ```
   length(outputs('List_rows')?['body/value'])
   ```
   - Click **OK**
   - Operator: **is greater than**
   - Right: `0`

6. In the **If yes** branch (duplicate found):
   - Add **Terminate** action
   - Status: **Failed**
   - Code: `409`
   - Message: Click **Expression** → Type:
   ```
   concat('Resume already exists for email: ', triggerBody()?['text_1'])
   ```

7. In the **If no** branch (no duplicate): continue building here

---

### STEP 6 — Save File to SharePoint

1. Inside the "no duplicate" branch, click **Add an action**
2. Search for **SharePoint** → Select **Create file**
3. Configure:
   - **Site Address**: Select your SharePoint site from dropdown
     - If not listed, paste the URL: `https://yourtenant.sharepoint.com/sites/ResumeMatcherDocs`
   - **Folder Path**: Click the folder icon → Navigate to → Select `/Resumes`
   - **File Name**: Select `filename` from Dynamic content (from the trigger)
   - **File Content**: Select `file_content` from Dynamic content (from the trigger)

4. **Rename this action** (optional but recommended):
   - Click the **...** (three dots) on the action → **Rename** → Type: `Save_File_to_SharePoint`

---

### STEP 7 — Extract Text from the Document

You have two options depending on the file type. We'll handle both.

**Option A — Use AI Builder (Simpler, recommended for most users):**

1. Click **Add an action**
2. Search for **AI Builder** → Select **Extract text from images or PDF documents**
3. Configure:
   - **Document/Image**: Select the **File Content** from the trigger (or from the SharePoint output)

**Note**: AI Builder's document processing works for PDFs. For DOCX, you may need a different approach.

**Option B — Use Two Parallel Branches (Handles Both PDF + DOCX):**

1. Click **Add an action** → Search for **Condition** → Select **Condition**
2. Configure:
   - Left: **Expression** → `toLower(triggerBody()?['text'])`
   - Operator: **ends with**
   - Right: `.pdf`

3. **If yes (PDF)** branch:
   - Add action → Search **AI Builder** → **Extract text from images or PDF documents**
   - Document: `file_content` (from trigger)
   - This handles both text-based PDFs and scanned PDFs (OCR built-in)
   - **Set a variable** afterward: Add action → **Initialize variable** (do this BEFORE the condition, actually)
   
   Let me restructure this properly:

**Better approach — handle both file types:**

1. **BEFORE the condition**, click **Add an action** → Search **Variable** → Select **Initialize variable**
   - Name: `extracted_text`
   - Type: **String**
   - Value: (leave empty)

2. Now add the **Condition** to check file type:
   - Left: **Expression** → `toLower(triggerBody()?['text'])`
   - Operator: **ends with**
   - Right: `.pdf`

3. **If yes (PDF)** branch:
   - Add action → **AI Builder** → **Extract text from images or PDF documents**
   - Document: `file_content` (from trigger)
   - Add action → **Variable** → **Set variable**
     - Name: `extracted_text`
     - Value: Select the **Text** output from the AI Builder action (from Dynamic content)

4. **If no (DOCX)** branch:
   - Add action → Search **Word Online (Business)** → Select **Convert Word Document to PDF**
     - Location: Select your SharePoint site
     - Document Library: `Resumes`
     - File: Use the file path from the "Save to SharePoint" step
   - Then use **AI Builder** → **Extract text** on the converted PDF
   - Add action → **Variable** → **Set variable**
     - Name: `extracted_text`
     - Value: Select the **Text** output from AI Builder

   **OR simpler DOCX approach:**
   - Add action → Search **HTTP** → Select **HTTP**
   - (This requires Premium) — Make an HTTP request to read the DOCX content
   
   **Simplest DOCX approach:**
   - Add action → Search for **Compose** → Select **Compose**
   - For DOCX: The file content from SharePoint can be read as text using the
     **Get file content** SharePoint action, but it's binary
   
   **Recommended simplest approach for DOCX:**
   - Convert DOCX to PDF first using **Word Online (Business)** connector
   - Then extract text from the PDF using AI Builder
   - This gives you one unified text extraction path

5. After the condition closes, you now have `extracted_text` variable populated regardless of file type.

---

### STEP 8 — Extract Email from Resume Text

This replicates `parser_service.py` line 27-35:
```python
email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
```

We already have the email from the trigger input, but let's also try to extract it from the text as a fallback (in case the user didn't provide it).

1. Click **Add an action** → Search **Compose** → Select **Compose**
2. Rename to: `Determine_Email`
3. In the Inputs field, use this **Expression**:
```
if(
  empty(triggerBody()?['text_1']),
  '',
  triggerBody()?['text_1']
)
```

This uses the email from the trigger input. If you want to also extract from text as fallback, you'd need an Azure Function or a GPT call — for now, the trigger email is sufficient since your `resume_service.py` requires it anyway.

---

### STEP 9 — Extract Skills Using Azure OpenAI (GPT-4o-mini)

This is the core intelligence step. It replicates `llm_parser.py` lines 118-173:

1. Click **Add an action**
2. Search for **HTTP** → Select **HTTP**
3. Rename this action to: `Extract_Skills_GPT`
4. Configure:

   - **Method**: `POST`
   
   - **URI**: 
   ```
   https://{YOUR-RESOURCE-NAME}.openai.azure.com/openai/deployments/gpt-4o-mini/chat/completions?api-version=2024-02-01
   ```
   Replace `{YOUR-RESOURCE-NAME}` with your Azure OpenAI resource name.

   - **Headers**: Click **+ Add new parameter** → Check **Headers**
     Add these headers:
     
     | Key | Value |
     |---|---|
     | `Content-Type` | `application/json` |
     | `api-key` | `{YOUR-AZURE-OPENAI-API-KEY}` |
     
     **Security note**: Instead of hardcoding the API key, use an **Environment Variable**:
     - In Power Automate, go to your Solution → Environment Variables → `AzureOpenAI_Key`
     - Reference it in the header value

   - **Body**: Click the body field and paste this JSON. Use the **Expression** editor to insert the `extracted_text` variable:

```json
{
  "messages": [
    {
      "role": "system",
      "content": "Extract all professional/technical skills from the given resume text. Return ONLY a JSON object with a single key 'skills' containing an array of skill name strings. Example: {\"skills\": [\"Python\", \"React\", \"AWS\", \"Agile\"]}. Include programming languages, frameworks, tools, platforms, methodologies. Normalize to common names (e.g., 'JavaScript' not 'JS', 'React' not 'React.js'). Do NOT include generic words like 'Design', 'Experience', 'Education'. Only include skills from or similar to this approved list: Python, Java, JavaScript, TypeScript, C++, C#, Go, Rust, PHP, FastAPI, Django, Flask, Spring Boot, Node.js, Express.js, React, Next.js, Angular, Vue, SQL, MySQL, PostgreSQL, MongoDB, Redis, Oracle, AWS, Azure, GCP, Docker, Kubernetes, Terraform, Linux, Jenkins, GitHub Actions, Pandas, NumPy, Scikit-learn, TensorFlow, PyTorch, Machine Learning, Deep Learning, REST API, GraphQL, Microservices, Git, Jira, Agile, Scrum."
    },
    {
      "role": "user",
      "content": "Extract skills from this resume:\n\n@{variables('extracted_text')}"
    }
  ],
  "temperature": 0,
  "response_format": { "type": "json_object" }
}
```

**To insert the variable in the body:**
- Type the JSON as above
- Where you see `@{variables('extracted_text')}`, click inside the JSON string at that position
- Switch to **Dynamic content** tab → Select `extracted_text` (your variable)
- Power Automate will insert it as: `@{variables('extracted_text')}`

5. Click **Save** to make sure this step is valid

---

### STEP 10 — Parse the GPT Response

1. Click **Add an action** → Search **Parse JSON** → Select **Parse JSON** (Data Operation)
2. Rename to: `Parse_GPT_Response`
3. Configure:
   - **Content**: Switch to **Expression** tab → Type:
   ```
   json(body('Extract_Skills_GPT')).choices[0].message.content
   ```
   Click **OK**
   
   **If that doesn't work**, try this approach instead:
   - **Content**: Select `Body` from Dynamic content of the HTTP action
   
   Then add a second Parse JSON:
   - Content: Select `choices` → first item → `message` → `content`

4. **Schema**: Click **Generate from sample** → Paste this sample:
```json
{
  "skills": ["Python", "FastAPI", "AWS", "Docker", "PostgreSQL"]
}
```
Click **Done** — it will generate:
```json
{
  "type": "object",
  "properties": {
    "skills": {
      "type": "array",
      "items": {
        "type": "string"
      }
    }
  }
}
```

**Alternative simpler approach without Parse JSON:**

Instead of Parse JSON, you can use Compose:

1. Click **Add an action** → **Compose**
2. Rename to: `Extract_Skills_Array`
3. Expression:
```
json(json(body('Extract_Skills_GPT')).choices[0].message.content).skills
```

This gives you the skills array directly.

---

### STEP 11 — Save Resume Record to Dataverse

This replicates `resume_repo.py` `create_resume()`:

1. Click **Add an action**
2. Search for **Dataverse** → Select **Add a new row**
3. Configure:
   - **Table name**: `Resumes` (select from dropdown)
   - **Filename**: Select `filename` from Dynamic content (trigger)
   - **Raw Text**: Select `extracted_text` variable from Dynamic content
   - **Email**: Select `email` from Dynamic content (trigger)
   - **Skills**: For this field, you need to convert the skills array to a JSON string.
     Switch to **Expression** tab → Type:
     ```
     string(outputs('Extract_Skills_Array'))
     ```
     Or if you used Parse JSON:
     ```
     string(body('Parse_GPT_Response')?['skills'])
     ```

4. Rename this action to: `Create_Resume_Row`

The `Created On` and `Modified On` fields are auto-populated by Dataverse.

---

### STEP 12 — Trigger Proactive Matching (Background)

This replicates the background thread in `resume.py` lines 82-86:
```python
threading.Thread(target=_run_proactive_match_background, args=(resume.id,), daemon=True).start()
```

In Power Automate, we trigger a separate flow asynchronously.

**Option A — Use a Child Flow (runs synchronously, simpler):**

1. Click **Add an action**
2. Search for **Run a Child Flow** → Select it
3. Select the flow: `Auto Match Resume to Jobs` (Flow 3.10 — build this separately)
4. Pass input: `resume_id` = the ID from the Dataverse row created in Step 11
   - From Dynamic content → select the row ID from `Create_Resume_Row`

**Option B — Use an HTTP trigger to call it asynchronously (recommended):**

This way the upload doesn't wait for matching to finish.

1. First, **create Flow 3.10** as a separate flow with an **HTTP trigger** (not manual)
2. Back in this flow, click **Add an action** → Search **HTTP** → Select **HTTP**
3. Method: `POST`
4. URI: The HTTP trigger URL from Flow 3.10
5. Body: `{ "resume_id": @{outputs('Create_Resume_Row')?['body/ID']} }`
6. **Turn on Asynchronous Pattern**: 
   - Click **...** on the HTTP action → **Settings** → Set **Asynchronous Pattern** to **Off**
   - This makes it fire-and-forget (won't wait for the matching flow to complete)

**Option C — Simplest: Use a Dataverse trigger on the other flow:**

1. Don't add anything here
2. Flow 3.10 uses trigger: **When a row is added** → Table: Resumes
3. It automatically fires whenever a new resume is created — zero config needed here

**Recommended: Option C** — it's the cleanest separation. The proactive matching flow triggers itself.

---

### STEP 13 — Return the Response

1. Click **Add an action**
2. Search for **Respond to a PowerApp or flow** → Select it
   
   **OR** if this will be called from Copilot Studio:
   Search for **Respond to Copilot** → Select **Return value(s) to Power Virtual Agents**

3. Click **+ Add an output** — add 4 outputs:

**Output 1 — resume_id:**
- Type: **Text** (or Number)
- Title: `resume_id`
- Value: Select from Dynamic content → `Create_Resume_Row` → The row ID
  - Expression: `outputs('Create_Resume_Row')?['body/cr_resumeid']`
  - Or just select the ID field from Dynamic content

**Output 2 — filename:**
- Type: **Text**
- Title: `filename`
- Value: Select `filename` from Dynamic content (trigger)

**Output 3 — skills:**
- Type: **Text**
- Title: `skills`
- Value: Expression → `string(outputs('Extract_Skills_Array'))`
  This returns the JSON string like: `["Python","FastAPI","AWS"]`

**Output 4 — message:**
- Type: **Text**
- Title: `message`
- Value: Type: `Resume uploaded and parsed successfully`

---

## Complete Flow Visual Summary

Here's what your finished flow looks like top to bottom:

```
┌─────────────────────────────────────────────────┐
│  TRIGGER: Manually trigger a flow               │
│  Inputs: filename (text),                        │
│          file_content (file),                    │
│          email (text)                            │
└──────────────────────┬──────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────┐
│  CONDITION: File Format Check                    │
│  filename ends with .pdf OR .docx               │
├──────────────┬──────────────────────────────────┤
│  If NO       │  If YES                          │
│  ┌────────┐  │                                  │
│  │Terminate│  │          │                       │
│  │Failed   │  │          ▼                       │
│  │Code:400 │  │  ┌──────────────────────┐       │
│  └────────┘  │  │ CONDITION: Email      │       │
│              │  │ email is empty?       │       │
│              │  ├───────┬──────────────┤       │
│              │  │If YES │  If NO       │       │
│              │  │Termin.│      │        │       │
│              │  │400    │      ▼        │       │
│              │  │       │ ┌──────────┐ │       │
│              │  │       │ │Dataverse │ │       │
│              │  │       │ │List rows │ │       │
│              │  │       │ │(check    │ │       │
│              │  │       │ │duplicate)│ │       │
│              │  │       │ └────┬─────┘ │       │
│              │  │       │      ▼        │       │
│              │  │       │ ┌──────────┐ │       │
│              │  │       │ │CONDITION │ │       │
│              │  │       │ │Dup found?│ │       │
│              │  │       │ ├────┬─────┤ │       │
│              │  │       │ │YES │ NO  │ │       │
│              │  │       │ │Term│  │   │ │       │
│              │  │       │ │409 │  ▼   │ │       │
│              │  │       │ │    │ ┌───────────┐ │
│              │  │       │ │    │ │SharePoint │ │
│              │  │       │ │    │ │Create file│ │
│              │  │       │ │    │ └─────┬─────┘ │
│              │  │       │ │    │       ▼       │
│              │  │       │ │    │ ┌───────────┐ │
│              │  │       │ │    │ │CONDITION  │ │
│              │  │       │ │    │ │PDF or DOCX│ │
│              │  │       │ │    │ ├─────┬─────┤ │
│              │  │       │ │    │ │PDF  │DOCX │ │
│              │  │       │ │    │ │AI   │Word  │ │
│              │  │       │ │    │ │Build│Online│ │
│              │  │       │ │    │ │+Set │+AI B.│ │
│              │  │       │ │    │ │var  │+Set  │ │
│              │  │       │ │    │ │     │var   │ │
│              │  │       │ │    │ └─────┴─────┘ │
│              │  │       │ │    │       │       │
│              │  │       │ │    │       ▼       │
│              │  │       │ │    │ ┌───────────┐ │
│              │  │       │ │    │ │HTTP: POST │ │
│              │  │       │ │    │ │Azure OpenAI││
│              │  │       │ │    │ │(extract   ││
│              │  │       │ │    │ │ skills)   ││
│              │  │       │ │    │ └─────┬─────┘ │
│              │  │       │ │    │       ▼       │
│              │  │       │ │    │ ┌───────────┐ │
│              │  │       │ │    │ │Parse JSON │ │
│              │  │       │ │    │ │(skills)   │ │
│              │  │       │ │    │ └─────┬─────┘ │
│              │  │       │ │    │       ▼       │
│              │  │       │ │    │ ┌───────────┐ │
│              │  │       │ │    │ │Dataverse  │ │
│              │  │       │ │    │ │Add new row│ │
│              │  │       │ │    │ │(Resumes)  │ │
│              │  │       │ │    │ └─────┬─────┘ │
│              │  │       │ │    │       ▼       │
│              │  │       │ │    │ ┌───────────┐ │
│              │  │       │ │    │ │Respond to │ │
│              │  │       │ │    │ │Copilot    │ │
│              │  │       │ │    │ │(4 outputs)│ │
│              │  │       │ │    │ └───────────┘ │
└──────────────┴──┴───────┴─┴────┴───────────────┘
```

---

## Detailed Configuration Reference

### All Dynamic Content References

| Step | Field | Source | Dynamic Content / Expression |
|---|---|---|---|
| Step 3 | Condition value | Trigger | `triggerBody()?['text']` (filename) |
| Step 4 | Condition value | Trigger | `triggerBody()?['text_1']` (email) |
| Step 5 | Filter rows | Trigger | `cr_email eq '@{triggerBody()?['text_1']}'` |
| Step 5 | Length check | Step 5 output | `length(outputs('List_rows')?['body/value'])` |
| Step 6 | File Name | Trigger | `triggerBody()?['text']` (filename) |
| Step 6 | File Content | Trigger | `triggerBody()?['file']` (file_content) |
| Step 7 | Document | Trigger | `triggerBody()?['file']` (file_content) |
| Step 7 | Set variable | AI Builder output | Text output from AI Builder |
| Step 9 | HTTP Body | Variable | `variables('extracted_text')` |
| Step 10 | Content | Step 9 output | `json(body('Extract_Skills_GPT')).choices[0].message.content` |
| Step 11 | Filename | Trigger | `triggerBody()?['text']` |
| Step 11 | Raw Text | Variable | `variables('extracted_text')` |
| Step 11 | Email | Trigger | `triggerBody()?['text_1']` |
| Step 11 | Skills | Step 10 output | `string(body('Parse_GPT_Response')?['skills'])` |
| Step 13 | resume_id | Step 11 output | Row ID from `Create_Resume_Row` |
| Step 13 | filename | Trigger | `triggerBody()?['text']` |
| Step 13 | skills | Step 10 output | `string(outputs('Extract_Skills_Array'))` |

---

## Error Handling Configuration

### Add Error Handling to Each Critical Step

For each action that could fail (HTTP calls, Dataverse operations), you should configure "run after" settings:

1. Click the **...** (three dots) on the action AFTER the HTTP call
2. Click **Configure run after**
3. Check: **is successful** (default) AND **has failed**
4. This lets you add a parallel error branch

**Add a Scope for the main logic:**

A cleaner approach is to wrap everything in a **Scope**:

1. After all your steps, add a **Scope** block
2. Move all your main steps inside the Scope
3. After the Scope, add a **Condition**:
   - Left: Expression → `result('Scope')?['status']`
   - Operator: **is equal to**
   - Right: `Failed`
4. If yes: Add **Respond to Copilot** with an error message
5. If no: (normal success path — should already be handled inside the Scope)

### Configure Retry Policy on HTTP Action

1. Click the **...** on the `Extract_Skills_GPT` HTTP action
2. Click **Settings**
3. Under **Networking**:
   - **Retry Policy**: Select **Exponential Interval**
   - **Count**: `3`
   - **Interval**: `PT1S` (1 second)
   - **Minimum Interval**: `PT1S`
   - **Maximum Interval**: `PT15S`
4. Click **Done**

This replicates your `retry_with_backoff(max_retries=2, base_delay=1.0, max_delay=10.0)`.

---

## Testing the Flow

### Test with a Sample PDF

1. Click **Save** (top right)
2. Click **Test** (top right)
3. Select **Manually** → Click **Test**
4. Fill in the inputs:
   - **filename**: `test_resume.pdf`
   - **file_content**: Click **Import** → Upload a real PDF resume
   - **email**: `test@example.com`
5. Click **Run flow**
6. Watch each step execute:
   - Green checkmark = success
   - Red X = failure (click to see error details)

### Verify Results

After a successful test:

1. **Check SharePoint**: Go to your Resumes library → verify the file was uploaded
2. **Check Dataverse**: Go to make.powerapps.com → Tables → Resumes → Data → verify the new row
3. **Check Skills**: Open the new row → verify the Skills column has a JSON array
4. **Test Duplicate**: Run the test again with the same email → should get 409 error

---

## Connecting to Copilot Studio

After the flow is built and tested:

1. Go to **copilotstudio.microsoft.com** → Open your agent
2. Click **Actions** → **+ Add an action**
3. Select **Power Automate cloud flow**
4. Find and select `Upload and Parse Resume`
5. Configure the action:
   - **Display name**: `Upload a resume`
   - **Description**: `Upload a new resume file (PDF or DOCX). Parses the document, extracts technical skills using AI, and saves to the database. Requires the filename, file content, and candidate email. Returns the resume ID, extracted skills list, and a confirmation message. Fails if the email already exists or file format is not PDF/DOCX.`
6. Configure input descriptions:
   - `filename`: "The name of the resume file (e.g., john_doe_resume.pdf)"
   - `file_content`: "The resume file in PDF or DOCX format"
   - `email`: "The candidate's email address (must be unique)"
7. Configure output descriptions:
   - `resume_id`: "The unique ID assigned to the new resume"
   - `filename`: "The filename that was uploaded"
   - `skills`: "JSON array of extracted technical skills"
   - `message`: "Success or error message"
8. Click **Save**

Now the agent can call this action when a user says "upload a resume" or "add a new candidate".

---

## Common Issues & Troubleshooting

| Issue | Cause | Fix |
|---|---|---|
| "The expression is invalid" | Wrong syntax in expression | Double-check `?['field_name']` syntax, ensure quotes match |
| HTTP 401 on Azure OpenAI | Wrong API key | Verify the key in Azure portal → Keys and Endpoint |
| HTTP 404 on Azure OpenAI | Wrong deployment name | Verify model deployment name matches the URI |
| Dataverse "column not found" | Wrong column logical name | Go to table → Columns → click column → copy "Logical name" |
| AI Builder "content not supported" | File isn't a real PDF | Ensure the file has actual content, not just an empty upload |
| "File content is too large" | Resume > 50MB | Add a size check condition before upload |
| Skills extraction returns empty | Resume text too short or garbled | Check `extracted_text` variable — may need better OCR |
| Duplicate not detected | Email column has different casing | Use `toLower()` in filter: `toLower(cr_email) eq toLower('...')` |

---

## Summary

This single flow replaces **6 Python files and 8 functions** from your backend:
- File format validation
- Email validation and uniqueness check
- PDF text extraction (with OCR fallback)
- DOCX text extraction
- AI-powered skill extraction (60+ skills)
- Database record creation
- Proactive matching trigger
- Success/error response
