"""GitHub Repository Stats tool for the Template MCP Server.

This tool fetches comprehensive statistics and information about GitHub repositories.
"""

import re
from datetime import datetime
from typing import Any, Dict, Optional

import httpx

from template_mcp_server.utils.pylogger import get_python_logger

logger = get_python_logger()

# GitHub API base URL
GITHUB_API_BASE = "https://api.github.com"


def parse_repo_identifier(repo_input: str) -> tuple[str, str]:
    """Parse various GitHub repository input formats.

    Args:
        repo_input: Repository identifier in various formats:
            - "owner/repo"
            - "https://github.com/owner/repo"
            - "https://github.com/owner/repo.git"

    Returns:
        Tuple of (owner, repo_name)

    Raises:
        ValueError: If the input format is invalid
    """
    # Remove .git suffix if present
    repo_input = repo_input.rstrip("/").replace(".git", "")

    # Try to extract owner/repo from URL
    url_pattern = r"github\.com/([^/]+)/([^/]+)"
    url_match = re.search(url_pattern, repo_input)
    if url_match:
        return url_match.group(1), url_match.group(2)

    # Try simple owner/repo format
    simple_pattern = r"^([^/]+)/([^/]+)$"
    simple_match = re.match(simple_pattern, repo_input)
    if simple_match:
        return simple_match.group(1), simple_match.group(2)

    raise ValueError(
        f"Invalid repository format: {repo_input}. "
        "Expected formats: 'owner/repo' or 'https://github.com/owner/repo'"
    )


async def get_github_repo_stats(
    repo_identifier: str,
    include_recent_activity: bool = True,
    include_contributors: bool = False,
    github_token: Optional[str] = None,
) -> Dict[str, Any]:
    """Fetch comprehensive statistics for a GitHub repository.

    TOOL_NAME=get_github_repo_stats
    DISPLAY_NAME=GitHub Repository Statistics
    USECASE=Retrieve detailed statistics and information about any GitHub repository
    INSTRUCTIONS=1. Provide repository identifier (owner/repo or URL), 2. Call function, 3. Receive comprehensive stats
    INPUT_DESCRIPTION=repo_identifier (string): GitHub repo in format 'owner/repo' or full URL. Optional: include_recent_activity (bool), include_contributors (bool), github_token (string)
    OUTPUT_DESCRIPTION=Dictionary with repository metadata, popularity metrics, activity indicators, and optional recent activity/contributors
    EXAMPLES=get_github_repo_stats("facebook/react"), get_github_repo_stats("https://github.com/microsoft/vscode")
    PREREQUISITES=Internet connection to access GitHub API
    RELATED_TOOLS=get_github_dependencies

    This tool uses GitHub's REST API to fetch repository information including stars,
    forks, issues, recent commits, releases, and contributor data.

    Args:
        repo_identifier: Repository in format "owner/repo" or full GitHub URL
        include_recent_activity: Whether to fetch recent commits and releases (default: True)
        include_contributors: Whether to fetch top contributors info (default: False)
        github_token: Optional GitHub personal access token for higher rate limits

    Returns:
        Dictionary containing comprehensive repository statistics

    Raises:
        ValueError: If repository identifier format is invalid
        httpx.HTTPError: If GitHub API request fails
    """
    try:
        # Parse the repository identifier
        owner, repo_name = parse_repo_identifier(repo_identifier)
        logger.info(f"Fetching stats for repository: {owner}/{repo_name}")

        # Setup headers for API requests
        headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "MCP-GitHub-Stats-Tool",
        }
        if github_token:
            headers["Authorization"] = f"token {github_token}"

        async with httpx.AsyncClient(timeout=30.0) as client:
            # Fetch main repository information
            repo_url = f"{GITHUB_API_BASE}/repos/{owner}/{repo_name}"
            repo_response = await client.get(repo_url, headers=headers)
            repo_response.raise_for_status()
            repo_data = repo_response.json()

            # Build the base stats dictionary
            stats = {
                "status": "success",
                "repository": {
                    "name": repo_data["name"],
                    "full_name": repo_data["full_name"],
                    "url": repo_data["html_url"],
                    "description": repo_data.get("description", "No description"),
                    "homepage": repo_data.get("homepage"),
                    "topics": repo_data.get("topics", []),
                },
                "metadata": {
                    "owner": owner,
                    "language": repo_data.get("language", "Not specified"),
                    "license": repo_data.get("license", {}).get("name", "No license"),
                    "created_at": repo_data["created_at"],
                    "updated_at": repo_data["updated_at"],
                    "pushed_at": repo_data.get("pushed_at"),
                    "default_branch": repo_data["default_branch"],
                    "is_archived": repo_data["archived"],
                    "is_fork": repo_data["fork"],
                },
                "popularity": {
                    "stars": repo_data["stargazers_count"],
                    "forks": repo_data["forks_count"],
                    "watchers": repo_data["watchers_count"],
                    "open_issues": repo_data["open_issues_count"],
                    "subscribers": repo_data.get("subscribers_count", 0),
                },
                "size": {
                    "size_kb": repo_data["size"],
                    "size_mb": round(repo_data["size"] / 1024, 2),
                },
            }

            # Fetch recent activity if requested
            if include_recent_activity:
                activity_data = {}

                # Get recent commits
                try:
                    commits_url = f"{GITHUB_API_BASE}/repos/{owner}/{repo_name}/commits"
                    commits_response = await client.get(
                        commits_url, headers=headers, params={"per_page": 5}
                    )
                    if commits_response.status_code == 200:
                        commits_data = commits_response.json()
                        activity_data["recent_commits"] = [
                            {
                                "sha": commit["sha"][:7],
                                "message": commit["commit"]["message"].split("\n")[0],
                                "author": commit["commit"]["author"]["name"],
                                "date": commit["commit"]["author"]["date"],
                            }
                            for commit in commits_data[:5]
                        ]
                except Exception as e:
                    logger.warning(f"Failed to fetch commits: {e}")
                    activity_data["recent_commits"] = []

                # Get latest release
                try:
                    releases_url = (
                        f"{GITHUB_API_BASE}/repos/{owner}/{repo_name}/releases/latest"
                    )
                    releases_response = await client.get(releases_url, headers=headers)
                    if releases_response.status_code == 200:
                        release_data = releases_response.json()
                        activity_data["latest_release"] = {
                            "tag": release_data["tag_name"],
                            "name": release_data.get("name", release_data["tag_name"]),
                            "published_at": release_data["published_at"],
                            "url": release_data["html_url"],
                        }
                    else:
                        activity_data["latest_release"] = None
                except Exception as e:
                    logger.warning(f"Failed to fetch latest release: {e}")
                    activity_data["latest_release"] = None

                stats["recent_activity"] = activity_data

            # Fetch contributors if requested
            if include_contributors:
                try:
                    contributors_url = (
                        f"{GITHUB_API_BASE}/repos/{owner}/{repo_name}/contributors"
                    )
                    contributors_response = await client.get(
                        contributors_url, headers=headers, params={"per_page": 5}
                    )
                    if contributors_response.status_code == 200:
                        contributors_data = contributors_response.json()
                        stats["top_contributors"] = [
                            {
                                "username": contrib["login"],
                                "contributions": contrib["contributions"],
                                "profile_url": contrib["html_url"],
                            }
                            for contrib in contributors_data[:5]
                        ]
                    else:
                        stats["top_contributors"] = []
                except Exception as e:
                    logger.warning(f"Failed to fetch contributors: {e}")
                    stats["top_contributors"] = []

            # Add rate limit info
            if "X-RateLimit-Remaining" in repo_response.headers:
                stats["rate_limit"] = {
                    "remaining": int(repo_response.headers["X-RateLimit-Remaining"]),
                    "limit": int(repo_response.headers["X-RateLimit-Limit"]),
                }

            logger.info(f"Successfully fetched stats for {owner}/{repo_name}")
            return stats

    except ValueError as e:
        logger.error(f"Invalid repository identifier: {e}")
        return {
            "status": "error",
            "error": "invalid_format",
            "message": str(e),
        }

    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            logger.error(f"Repository not found: {repo_identifier}")
            return {
                "status": "error",
                "error": "not_found",
                "message": f"Repository '{repo_identifier}' not found. It may be private or does not exist.",
            }
        elif e.response.status_code == 403:
            logger.error("GitHub API rate limit exceeded")
            return {
                "status": "error",
                "error": "rate_limit",
                "message": "GitHub API rate limit exceeded. Try again later or provide a github_token.",
            }
        else:
            logger.error(f"GitHub API error: {e}")
            return {
                "status": "error",
                "error": "api_error",
                "message": f"GitHub API returned error: {e.response.status_code}",
            }

    except Exception as e:
        logger.error(f"Unexpected error fetching GitHub stats: {e}")
        return {
            "status": "error",
            "error": "unexpected_error",
            "message": f"An unexpected error occurred: {str(e)}",
        }

