\# Sarvam AI Voice Assistant



A bilingual AI voice assistant built using Sarvam AI that supports Telugu and English conversations through both text and voice.



\## Features



\- \*\*AI Conversations:\*\* Generate responses using Sarvam's language model.

\- \*\*Voice Recognition:\*\* Convert spoken input into text using Sarvam Speech-to-Text.

\- \*\*AI Voice Responses:\*\* Convert AI-generated responses into speech using Sarvam Text-to-Speech.

\- \*\*Telugu and English:\*\* Support for bilingual conversations and code-mixed speech.

\- \*\*Conversation History:\*\* Save conversations using SQLite.

\- \*\*Conversation Management:\*\* Search, open, rename, and delete previous conversations.



\## Technology Stack



\- Python

\- Flask

\- Sarvam AI SDK

\- SQLite

\- HTML, CSS, JavaScript

\- Python-dotenv



\## Project Setup



\### 1. Clone the repository



```bash

git clone YOUR\_GITHUB\_REPOSITORY\_URL

cd sarvam-project

```



\### 2. Create a virtual environment



```bash

python -m venv venv

```



Activate it on Windows PowerShell:



```powershell

.\\venv\\Scripts\\Activate.ps1

```



\### 3. Install dependencies



```bash

pip install -r requirements.txt

```



\### 4. Configure the API key



Create a `.env` file in the project directory:



```env

SARVAM\_API\_KEY=your\_sarvam\_api\_key\_here

```



Replace the placeholder with your own Sarvam API key.



\### 5. Run the application



```bash

python app.py

```



Open the application in your browser:



http://127.0.0.1:5000



\## Environment Variables



| Variable | Description |

|---|---|

| `SARVAM\_API\_KEY` | Sarvam AI API subscription key |

| `DATABASE\_PATH` | Optional custom SQLite database location |

| `PORT` | Port used by the Flask application |

| `FLASK\_DEBUG` | Enables Flask debug mode when set to `true` |



\## Security



\- Never upload your `.env` file or API key to GitHub.

\- Use `.env.example` as a template.

\- Configure API keys through environment variables when deploying.



\## License



Add a license before distributing this project under specific reuse terms.

