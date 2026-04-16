\# LinkedIn Posting Agent â€” One-Shot Prompt

Copy everything below the line into a fresh Claude Code session in an empty folder.

\---

Build me a LinkedIn Posting Agent â€” a local web app that researches competitor content, writes posts, generates images, and shows everything in a dashboard. One command to start, everything happens in the browser.

\#\# What it does

\`python tools/run.py\` starts a local server at \`localhost:3000\`. The browser shows a dashboard where I configure my profile once (saved to localStorage), then type a topic and hit Generate. The pipeline runs: research â†’ write â†’ generate images â†’ display results.

\#\# The pipeline (4 steps)

\#\#\# Step 1: Research â€” Apify scraping \\+ Gemini grounding

\*\*Scrape competitor LinkedIn profiles via Apify:\*\*

\- Use \`supreme\_coder/linkedin-profile-scraper\` actor (no cookies needed)    
\- Apify API: \`POST https://api.apify.com/v2/acts/supreme\_coder\~linkedin-profile-scraper/runs\` with \`Authorization: Bearer {token}\` header    
\- Input format: \`{"urls": \[{"url": "https://linkedin.com/in/person1"}, {"url": "https://linkedin.com/in/person2"}\]}\`    
\- Poll \`GET /actor-runs/{runId}\` every 5s until SUCCEEDED, then fetch \`GET /datasets/{datasetId}/items\`    
\- Extract: author name, headline, post content (first 500 chars), likes, comments, reposts, posting date    
\- Sort results by engagement (likes \\+ comments Ã— 3\\)

\*\*Research broader trends with Gemini grounding:\*\*

\- Use \`google-genai\` Python package: \`from google import genai\` / \`from google.genai import types\`    
\- Model: \`gemini-2.5-flash\` with \`types.Tool(google\_search=types.GoogleSearch())\` for grounding    
\- Prompt includes the top 15 scraped posts with engagement numbers, asks what's working, what hooks perform, what topics trend    
\- Output: research\\\_brief.json with competitors, top\\\_posts, and trends\\\_analysis

\#\#\# Step 2: Write posts with Gemini

\- Model: \`gemini-2.5-flash\`, temperature 0.9    
\- System instruction includes: user's name, role, industry, audience, tone    
\- The prompt includes: the research brief, competitor data, trend analysis, content pillars, and the user's specific topic for this session    
\- Tone presets: \`thought\_leader\`, \`casual\_expert\`, \`educational\`, \`corporate\`, \`motivational\` â€” or a custom string    
\- Number of posts is configurable (1, 3, or 5\\)    
\- Each post in the JSON output has: day, time, format (story/listicle/hot\\\_take/case\\\_study/carousel\\\_outline/how\\\_to), hook, body, cta, hashtags, rationale (why this post was written this way), competitor\\\_note (which competitor inspired it)    
\- Strip markdown code fences from Gemini response before parsing JSON    
\- Handle JSON parse errors with a clear error message

\#\#\# Step 3: Generate images with Gemini

\- Model: \`gemini-2.5-flash-image\` with \`response\_modalities=\["IMAGE"\]\`    
\- Extract image bytes: \`part.inline\_data.data\`, then \`Image.open(io.BytesIO(raw))\` to get a PIL Image    
\- Resize to 1200Ã—627 with \`Image.LANCZOS\`    
\- Save as PNG to \`output/images/post\_{n}\_{day}.png\`

\*\*Image style â€” THIS IS CRITICAL, do not change:\*\* The images must be ultra-realistic photographs of everyday scenes with the post's hook text naturally placed in the scene. Two styles that alternate:

Style 1 â€” Everyday objects with text: parking ticket on a car windshield with the hook printed on the ticket, handwritten note on a coffee shop napkin, sticky note on a laptop, receipt on a restaurant table, note pinned to a cork board, crumpled paper on a park bench. All ultra-realistic, natural lighting, shallow depth of field.

Style 2 â€” Signs and billboards with the hook: Times Square digital billboard, London bus stop ad, highway roadside billboard, neon shop window sign, movie theater marquee, chalkboard outside a cafe. All ultra-realistic, cinematic, atmospheric.

Build a list of 6 scene templates and 6 sign templates with \`{text}\` placeholders. Alternate between styles for each post. Truncate hook to first line, max 80 chars.

\#\#\# Step 4: Serve results in the dashboard

The dashboard is a single HTML page served by the Python server (inlined CSS/JS). No frameworks.

\#\# Architecture

linkedin-agent/

  .env                    \\\# GEMINI\\\_API\\\_KEY, APIFY\\\_API\\\_KEY

  .env.example

  .gitignore

  requirements.txt        \\\# google-genai, httpx, python-dotenv, Pillow, pyyaml

  tools/

    \\\_\\\_init\\\_\\\_.py

    research.py           \\\# Apify scraping \\+ Gemini grounding

    writer.py             \\\# Post generation

    images.py             \\\# Image generation with realistic photo templates

    server.py             \\\# Local HTTP server with API endpoints

    app.py                \\\# Builds the dashboard HTML

    run.py                \\\# Entry point â€” starts server

  output/

    research\\\_brief.json

    posts.json

    images/

\#\# The server (\`tools/server.py\`)

Python's built-in \`http.server\` â€” no Flask, no frameworks. Routes:

\- \`GET /\` â†’ serves the dashboard HTML (from \`app.py\`)    
\- \`GET /api/status\` â†’ returns \`{status, step, error}\` (idle/running/done/error)    
\- \`POST /api/generate\` â†’ receives config JSON, starts pipeline in a background thread, returns immediately    
\- \`GET /api/results\` â†’ returns \`{research, posts, images}\` â€” images as \`/images/filename.png\` paths    
\- \`GET /images/{filename}\` â†’ serves generated PNGs

The pipeline runs in a \`threading.Thread\` and updates a shared \`state\` dict so the frontend can poll \`/api/status\`.

\#\# The dashboard (\`tools/app.py\`)

A single function \`build\_app\_html()\` that returns the full HTML string with inlined CSS and JS.

\*\*Design:\*\* Light, clean, professional. NOT dark mode. NOT AI-gradient-purple-neon. Think Notion â€” white/light gray background, system font stack, zinc color palette (\\\#18181b, \\\#52525b, \\\#71717a, \\\#a1a1aa, \\\#e4e4e7, \\\#fafafa). One dark accent for buttons (\\\#18181b). Subtle borders, no shadows except light hover effects.

\*\*Layout:\*\*

Top bar: "LinkedIn Agent" title \\+ "Settings" text button \\+ "Generate" dark button

Settings drawer (hidden by default, toggles open): 3 rows of fields â€” name, role, industry, audience, tone dropdown, competitors (textarea, one per line), content pillars (textarea, one per line). Save button stores to localStorage. After first save, drawer stays hidden.

Main area â€” compose section always visible after setup:

\- Large textarea: "What's this post about?" placeholder    
\- Controls row: post count dropdown (1 / 3 / 5\\) \\+ Generate button

Below compose â€” states:

\- Welcome state (first visit, no profile saved): "Set up your profile first" \\+ button to open settings    
\- Loading state: spinner \\+ step text (polls \`/api/status\`)    
\- Error state: message \\+ retry button    
\- Results: collapsible research brief section \\+ post cards

\*\*Post cards â€” each card has:\*\*

\- Generated image at top (if available)    
\- Meta badges: day (green), time (yellow), format (gray)    
\- Hook text (bold, 15px)    
\- "Show full post" toggle that expands/collapses the body with smooth CSS transition    
\- CTA text    
\- Hashtags    
\- Character count (X / 3,000 â€” red if over LinkedIn's limit)    
\- Insight box (gray left-border): rationale text \\+ competitor note    
\- Action buttons row: "Copy text" (copies body \\+ CTA \\+ hashtags to clipboard, shows "Copied" feedback for 2s) \\+ "Download image" (triggers file download)

\*\*localStorage:\*\* Profile config saved under key \`linkedin\_agent\_profile\`. On page load, if profile exists, populate fields and show compose area. Auto-save on every generate.

\#\# How to run

cd linkedin-agent

python \\-m venv .venv && source .venv/bin/activate

pip install \\-r requirements.txt

\\\# Add your keys to .env

python tools/run.py

\\\# Opens at http://localhost:3000

\#\# API keys

Both go in \`.env\` at project root:

GEMINI\\\_API\\\_KEY=your-key

APIFY\\\_API\\\_KEY=your-key

Load env vars lazily at call time (not at module import) so the server picks up \`.env\` changes without restart. Use \`load\_dotenv()\` inside a helper function that each module calls.

\#\# Important

\- Use \`from \_\_future\_\_ import annotations\` in all Python files (Python 3.9 compat)    
\- All API calls use \`Authorization: Bearer\` header for Apify (not query params)    
\- Gemini image response needs \`part.inline\_data.data\` â†’ \`io.BytesIO\` â†’ \`PIL.Image.open()\` â†’ resize â†’ save. The \`as\_image()\` method doesn't return a PIL Image.    
\- The writer prompt asks Gemini to return ONLY a JSON array. Strip markdown fences if present. Wrap \`json.loads\` in try/except.    
\- The dashboard must work as a real tool â€” copy text and download image are the most important buttons. Someone should be able to generate a post and immediately paste it into LinkedIn.    
\- Keep the code clean and simple. This is a tutorial project.

