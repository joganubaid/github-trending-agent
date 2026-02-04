# 🗑️ Cleanup & Delete System - Complete Guide

## Overview

Your GitHub Trending Agent now has a **complete cleanup system** to delete repos, free up disk space, and manage your workspace!

---

## 🎯 Features

✅ **Delete Specific Repos** - Remove repos you don't need  
✅ **Delete Multiple at Once** - Batch deletion  
✅ **Delete Old Repos** - Auto-cleanup repos older than X days  
✅ **Delete All** - Nuclear option (with safety checks)  
✅ **Clean Cache** - Remove cached trending data  
✅ **Workspace Stats** - See what's using space  
✅ **Size Tracking** - Know how much space you're freeing  
✅ **History Management** - Optionally remove from history.json  

---

## 🚀 Usage Methods

### Method 1: Interactive Menu (Easiest!)

```bash
cd C:\github-trending-agent
cleanup.bat
```

**Menu options:**
```
1. Show workspace statistics
2. Delete a specific repo
3. Delete repos older than 7 days
4. Clean cache files
5. Delete ALL repos (DANGER!)
6. Exit
```

---

### Method 2: Command Line

```bash
cd C:\github-trending-agent

# Show statistics
python api\services\cleanup.py stats

# Delete specific repo
python api\services\cleanup.py delete facebook/react

# Delete old repos (7 days)
python api\services\cleanup.py delete-old 7

# Clean cache
python api\services\cleanup.py clean-cache

# Delete ALL (requires confirmation)
python api\services\cleanup.py delete-all
```

---

### Method 3: REST API

**Start your server first:**
```bash
cd C:\github-trending-agent\api
python main.py
```

**Then use these endpoints:**

#### Get Workspace Stats
```bash
curl http://localhost:8000/api/cleanup/stats
```

**Response:**
```json
{
  "total_repos": 5,
  "total_size_mb": 450.25,
  "repos": [
    {
      "name": "facebook/react",
      "size_mb": 150.5,
      "last_modified": "2026-01-28T10:30:00",
      "path": "C:\\github-trending-workspace\\facebook_react"
    }
  ]
}
```

#### Delete Specific Repo
```bash
curl -X DELETE http://localhost:8000/api/cleanup/repo \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "facebook/react", "remove_from_history": true}'
```

**Response:**
```json
{
  "repo": "facebook/react",
  "deleted": true,
  "size_freed_mb": 150.5,
  "message": "✅ Deleted facebook/react (150.50 MB freed) and removed from history",
  "removed_from_history": true
}
```

#### Delete Multiple Repos
```bash
curl -X DELETE http://localhost:8000/api/cleanup/repos \
  -H "Content-Type: application/json" \
  -d '{"repo_names": ["facebook/react", "vercel/next.js"]}'
```

#### Delete Old Repos
```bash
curl -X DELETE http://localhost:8000/api/cleanup/old \
  -H "Content-Type: application/json" \
  -d '{"days": 7}'
```

#### Clean Cache
```bash
curl -X DELETE http://localhost:8000/api/cleanup/cache
```

#### Delete ALL (DANGER!)
```bash
curl -X DELETE "http://localhost:8000/api/cleanup/all?confirm=true"
```

---

### Method 4: Claude Desktop (MCP)

**After integrating the MCP tools, you can ask Claude:**

```
You: "Show me my workspace statistics"
Claude: [Uses github_workspace_stats tool]
Returns: Total repos, sizes, largest repos

You: "Delete the facebook/react repo"
Claude: [Uses github_delete tool]
Returns: Deletion confirmation + space freed

You: "Clean up repos older than 30 days"
Claude: [Uses github_clean_old tool]
Returns: How many deleted + space freed

You: "What's my largest repo?"
Claude: [Uses github_workspace_stats]
Returns: Sorted list, shows biggest first
```

---

## 📊 Example Workflows

### Daily Cleanup Routine

```bash
# 1. Check what you have
python api\services\cleanup.py stats

# 2. Delete old stuff
python api\services\cleanup.py delete-old 7

# 3. Clean cache
python api\services\cleanup.py clean-cache
```

### Before Testing New Repos

```bash
# Free up space by removing old tests
cleanup.bat
# Choose option 3 (delete repos older than 7 days)
```

### After Project Exploration

```
You to Claude: "I'm done testing, delete the repos I cloned today"
Claude: [Gets history, deletes recent repos]
```

---

## 🔒 Safety Features

### 1. **Confirmation for Delete All**
```python
# Requires explicit confirm=True
cleanup.delete_all_repos(confirm=True)
```

### 2. **Permission Error Handling**
```
If files are in use:
❌ Permission denied. Close any programs using files from facebook/react
```

### 3. **History Preservation Option**
```python
# Keep history but delete files
cleanup.delete_repo("facebook/react", remove_from_history=False)
```

### 4. **Size Preview Before Delete**
```
Shows: "facebook/react - 150.5 MB" 
Before: Confirming deletion
```

---

## 💾 Disk Space Management

### View Space Usage

```bash
python api\services\cleanup.py stats
```

**Output:**
```
📊 Workspace Statistics:
Total Repos: 8
Total Size: 1250.75 MB

Repositories:
  📦 facebook/llama - 450.25 MB
  📦 vercel/next.js - 320.50 MB
  📦 openai/gpt-4 - 180.00 MB
  ...
```

### Smart Cleanup Strategy

**Keep repos < 7 days old:**
```bash
python api\services\cleanup.py delete-old 7
```

**Keep only top projects:**
```python
# Get stats, manually delete large unused repos
stats = cleanup.get_workspace_stats()
# Delete largest repos you don't need
```

---

## 🎨 Integration Examples

### With n8n

**Workflow: Auto-cleanup every week**

```
1. Schedule Trigger (Weekly, Sunday 2 AM)
   ↓
2. HTTP Request
   DELETE http://localhost:8000/api/cleanup/old
   Body: {"days": 14}
   ↓
3. HTTP Request (Get Stats)
   GET http://localhost:8000/api/cleanup/stats
   ↓
4. Send Notification
   Message: "Cleaned up workspace. {total_size_mb} MB remaining"
```

### With Python Script

```python
from api.services.cleanup import CleanupService

cleanup = CleanupService()

# Get stats
stats = cleanup.get_workspace_stats()
print(f"Total: {stats['total_size_mb']} MB")

# Delete specific repo
result = cleanup.delete_repo("facebook/react")
if result['deleted']:
    print(f"Freed: {result['size_freed_mb']} MB")

# Clean old repos
result = cleanup.clean_old_repos(days=30)
print(f"Deleted {result['deleted']} old repos")
```

---

## 📝 API Response Examples

### Success Response
```json
{
  "repo": "facebook/react",
  "deleted": true,
  "size_freed_mb": 150.5,
  "message": "✅ Deleted facebook/react (150.50 MB freed)",
  "removed_from_history": true
}
```

### Error Response
```json
{
  "repo": "facebook/react",
  "deleted": false,
  "size_freed_mb": 0,
  "message": "Repository not found: facebook/react",
  "removed_from_history": false
}
```

### Multiple Delete Response
```json
{
  "total": 3,
  "deleted": 2,
  "failed": 1,
  "total_size_freed_mb": 380.75,
  "details": [
    {"repo": "facebook/react", "deleted": true, "size_freed_mb": 150.5},
    {"repo": "vercel/next.js", "deleted": true, "size_freed_mb": 230.25},
    {"repo": "nonexistent/repo", "deleted": false, "size_freed_mb": 0}
  ]
}
```

---

## 🔧 Advanced Usage

### Delete Only Large Repos

```python
from api.services.cleanup import CleanupService

cleanup = CleanupService()
stats = cleanup.get_workspace_stats()

# Delete repos > 200 MB
large_repos = [
    repo['name'] 
    for repo in stats['repos'] 
    if repo['size_mb'] > 200
]

result = cleanup.delete_multiple(large_repos)
print(f"Freed: {result['total_size_freed_mb']} MB")
```

### Selective Deletion

```python
# Keep only repos from specific orgs
keep_orgs = ['facebook', 'google', 'microsoft']

to_delete = [
    repo['name'] 
    for repo in stats['repos']
    if repo['name'].split('/')[0] not in keep_orgs
]

cleanup.delete_multiple(to_delete)
```

---

## ⚠️ Important Notes

1. **Deletion is permanent** - Files are removed, not moved to Recycle Bin
2. **Close programs first** - Files in use cannot be deleted
3. **History removal** - Optional, but recommended to keep database clean
4. **Cache vs Repos** - Cache files (trending.json) are separate from repos
5. **No undo** - Once deleted, repos must be re-cloned

---

## 🎯 Quick Reference

| What You Want | Command |
|---------------|---------|
| See what I have | `python api\services\cleanup.py stats` |
| Delete one repo | `python api\services\cleanup.py delete facebook/react` |
| Delete old repos | `python api\services\cleanup.py delete-old 7` |
| Clean cache | `python api\services\cleanup.py clean-cache` |
| Interactive menu | `cleanup.bat` |
| Delete via API | `DELETE http://localhost:8000/api/cleanup/repo` |
| Claude delete | "Delete the facebook/react repo" |

---

## 🎉 Summary

You now have **5 ways** to cleanup your workspace:

1. ✅ **cleanup.bat** - Interactive menu
2. ✅ **CLI commands** - Quick terminal commands
3. ✅ **REST API** - For automation (n8n, scripts)
4. ✅ **Claude Desktop** - Natural language
5. ✅ **Python import** - Custom scripts

**No more manual file deletion!** 🚀

---

## 🚀 Next Steps

1. **Try it now:**
   ```bash
   cleanup.bat
   ```

2. **Set up auto-cleanup:**
   - Use n8n to auto-delete old repos weekly
   - Or add to your daily routine

3. **Monitor disk space:**
   - Check stats regularly
   - Delete large repos you don't need

**Keep your workspace clean and fast!** ✨
