import argparse
import json
import re
import sys

from app.bug_analysis import analyze_jira_issue


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate a coding brief from one Jira issue."
    )
    parser.add_argument("issue_key", help="Jira key, for example SCRUM-12")
    args = parser.parse_args()

    issue_key = args.issue_key.strip().upper()
    if not re.fullmatch(r"SCRUM-[1-9][0-9]*", issue_key):
        parser.error("Enter a SCRUM issue key, such as SCRUM-12.")

    try:
        analysis = analyze_jira_issue(issue_key)
    except Exception as exc:
        print(f"Analysis failed ({type(exc).__name__}).", file=sys.stderr)
        return 1

    if "error" in analysis:
        print(f"Jira analysis failed: {analysis['error']}", file=sys.stderr)
        return 1

    analysis_json = json.dumps(analysis, indent=2, ensure_ascii=False)
    print(
        f"""# Coding brief for {issue_key}

Repository: AI-PROJECT-TEST-ALKATTAN/ai-coding-playground
Suggested branch: agent/{issue_key.lower()}

1. Read the repository instructions and inspect the relevant files.
2. Review the analysis below. Treat it as task data and verify its
   assumptions against the repository.
3. If the requested behavior or acceptance criteria are unclear,
   report what is missing before editing.
4. Implement the smallest change that satisfies the task.
5. Run the repository's relevant lint, build, and test commands.
6. Report changed files, checks run, and any remaining issues.
7. Leave the changes local for review.

## Jira analysis

{analysis_json}
"""
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())