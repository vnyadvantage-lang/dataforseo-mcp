# DataForSEO MCP Server

Keyword research for Etsy via DataForSEO API. Replaces eRank for automated SEO workflows in Portraithy/Sambanis shops.

## Tools

| Tool | Description |
|---|---|
| `dfs_keyword_search_volume` | Monthly search volume, CPC, competition |
| `dfs_keyword_ideas` | Keyword ideas from seed keywords (like eRank) |
| `dfs_keyword_suggestions` | Long-tail suggestions containing seed keyword |
| `dfs_related_keywords` | Semantically related keywords via Google SERP |
| `dfs_keyword_trends` | Historical trends since 2019 (seasonality) |
| `dfs_domain_keywords` | Keywords for a domain (competitor analysis) |
| `dfs_account_balance` | Check DataForSEO account balance |

## Installation

```bash
git clone https://github.com/vnyadvantage-lang/dataforseo-mcp.git
cd dataforseo-mcp
pip3 install -r requirements.txt
```

## Claude Desktop Config

Edit `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "dataforseo": {
      "command": "python3",
      "args": ["/Users/YOUR_USERNAME/dataforseo-mcp/server.py"],
      "env": {
        "DATAFORSEO_LOGIN": "your@email.com",
        "DATAFORSEO_PASSWORD": "your_password"
      }
    }
  }
}
```

Get your actual path with: `cd dataforseo-mcp && pwd`

## Test

Restart Claude Desktop and ask:
```
Find 20 keyword ideas for "custom portrait" for the US market
```

## Requirements

- Python 3.10+
- DataForSEO account: https://dataforseo.com
- Recommended balance: $50+
