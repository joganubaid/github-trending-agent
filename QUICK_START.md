# 🚀 QUICK START GUIDE

## Installation (5 minutes)

1. **Install Python dependencies:**
   ```bash
   cd C:\github-trending-agent
   pip install -r requirements.txt
   ```

2. **Verify Git is installed:**
   ```bash
   git --version
   ```

3. **Edit config.json** (optional):
   - Adjust keywords for your interests
   - Set max_repos_per_run to 3 for testing

## First Run

**Option 1: Automated (Recommended)**
```bash
run_agent.bat
```

**Option 2: Step by Step**
```bash
# Run the agent CLI
python agent.py
```

**Option 3: Ask Claude**
Just say: "Run my GitHub trending agent"

## After Running

**View Results:**
```bash
python skills/analyze_repo.py [repo-name]
```

**Check Trending:**
```bash
python agent.py --help
```

**Ask Claude:**
- "Analyze my trending agent results"
- "What LLM projects did we find today?"
- "Explain the [repo-name] project to me"

## Daily Usage with Claude

1. Morning: "Run my trending agent"
2. Claude executes and reports findings
3. "Tell me more about [interesting-repo]"
4. Claude reads the repo and explains it
5. Manually explore promising ones!

## Automation

**Windows Task Scheduler:**
1. Open Task Scheduler
2. Create Basic Task → "GitHub Trending Agent"
3. Daily at 9:00 AM
4. Start Program: `C:\github-trending-agent\run_agent.bat`

## Tips

✅ Start small (max 3 repos) to test
✅ Customize keywords in config.json  
✅ Check results before exploring repos
✅ Some repos need manual setup (API keys, etc.)
✅ Large builds can take 10+ minutes

## Common Commands

```bash
# Full pipeline
run_agent.bat

# Run the agent CLI
python agent.py

# Fetch trending repos  
python skills/fetch_trending.py

# Analyze a specific repo
python skills/analyze_repo.py owner/repo

# Clone a repo
python skills/clone_repo.py owner/repo
```

That's it! You're ready to automatically discover and test trending repos! 🎉
