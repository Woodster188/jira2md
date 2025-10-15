import argparse
import os
import re
from pathlib import Path
from jira import JIRA
from jira2markdown import convert as jira2md_convert
from pathvalidate import sanitize_filename
import requests
from dotenv import load_dotenv

def get_jira_connection(jira_url, username, api_token):
    options = {'server': jira_url}
    return JIRA(options, basic_auth=(username, api_token))

def fetch_issue(jira, issue_key):
    fields = 'summary,description,attachment'
    return jira.issue(issue_key, fields=fields)

def fetch_attachments(issue, download_dir, jira):
    result = []
    for attachment in issue.fields.attachment:
        url = attachment.content
        local_path = Path(download_dir) / attachment.filename
        resp = requests.get(url, auth=(jira._session.auth[0], jira._session.auth[1]))
        with open(local_path, "wb") as f:
            f.write(resp.content)
        result.append(f"![{attachment.filename}]({local_path.name})")
    return result

def sanitize_title(title):
    name = sanitize_filename(title.strip())
    name = re.sub(r'[\s]+', '_', name)
    return name

def extract_image_links(markdown_text, attachments_md):
    if attachments_md:
        markdown_text += "\n\n" + "\n".join(attachments_md)
    return markdown_text

def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description="Экспорт Jira задачи в Markdown.")
    parser.add_argument("issue_key", help="Код задачи в формате PROJECT-123")
    parser.add_argument("--output-dir", default="output", help="Директория для сохранения Markdown (и вложений).")
    args = parser.parse_args()

    jira_url = os.getenv("JIRA_URL")
    username = os.getenv("JIRA_USERNAME")
    api_token = os.getenv("JIRA_API_TOKEN")

    if not all([jira_url, username, api_token]):
        print("Ошибка: переменные JIRA_URL, JIRA_USERNAME, JIRA_API_TOKEN должны быть заданы в .env")
        return

    os.makedirs(args.output_dir, exist_ok=True)
    jira = get_jira_connection(jira_url, username, api_token)
    issue = fetch_issue(jira, args.issue_key)
    summary = issue.fields.summary
    description = issue.fields.description or 'Нет описания'
    title = sanitize_title(summary)
  
    markdown_text = f"# {summary}\n\n"
    markdown_text += jira2md_convert(description)

    attachments_md = fetch_attachments(issue, args.output_dir, jira)
    markdown_text = extract_image_links(markdown_text, attachments_md)

    filename = Path(args.output_dir) / f"{title}.md"
    with open(filename, "w", encoding="utf-8") as mdfile:
        mdfile.write(markdown_text)

    print(f"Markdown файл задачи сохранён: {filename}")

if __name__ == "__main__":
    main()
