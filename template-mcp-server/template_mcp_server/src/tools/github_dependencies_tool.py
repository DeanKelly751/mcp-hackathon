"""GitHub Dependency Scanner tool for the Template MCP Server.

This tool scans GitHub repositories for their dependencies and checks if they're up-to-date.
"""

import base64
from typing import Any, Dict, List, Optional

import httpx

from template_mcp_server.utils.pylogger import get_python_logger

from .github_stats_tool import parse_repo_identifier

logger = get_python_logger()

GITHUB_API_BASE = "https://api.github.com"


def parse_requirements_txt(content: str) -> List[Dict[str, str]]:
    """Parse requirements.txt format dependencies.

    Args:
        content: Raw content of requirements.txt file

    Returns:
        List of dictionaries with package name and version
    """
    dependencies = []
    for line in content.split("\n"):
        line = line.strip()
        # Skip comments and empty lines
        if not line or line.startswith("#"):
            continue

        # Parse package name and version
        if "==" in line:
            package, version = line.split("==", 1)
            dependencies.append(
                {
                    "package": package.strip(),
                    "version": version.strip().split("#")[0].strip(),
                    "type": "pinned",
                }
            )
        elif ">=" in line:
            package, version = line.split(">=", 1)
            dependencies.append(
                {
                    "package": package.strip(),
                    "version": f">={version.strip().split('#')[0].strip()}",
                    "type": "minimum",
                }
            )
        else:
            # Package without version specifier
            package = line.split("[")[0].strip()  # Remove extras like [dev]
            dependencies.append(
                {"package": package, "version": "unspecified", "type": "unpinned"}
            )

    return dependencies


def parse_package_json(content: str) -> List[Dict[str, str]]:
    """Parse package.json format dependencies.

    Args:
        content: Raw content of package.json file

    Returns:
        List of dictionaries with package name and version
    """
    import json

    dependencies = []
    try:
        data = json.loads(content)

        # Parse regular dependencies
        if "dependencies" in data:
            for package, version in data["dependencies"].items():
                dependencies.append(
                    {
                        "package": package,
                        "version": version,
                        "type": "production",
                        "category": "dependencies",
                    }
                )

        # Parse dev dependencies
        if "devDependencies" in data:
            for package, version in data["devDependencies"].items():
                dependencies.append(
                    {
                        "package": package,
                        "version": version,
                        "type": "development",
                        "category": "devDependencies",
                    }
                )

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse package.json: {e}")

    return dependencies


def parse_pyproject_toml(content: str) -> List[Dict[str, str]]:
    """Parse pyproject.toml format dependencies.

    Args:
        content: Raw content of pyproject.toml file

    Returns:
        List of dictionaries with package name and version
    """
    dependencies = []
    lines = content.split("\n")
    in_dependencies = False
    in_dev_dependencies = False

    for line in lines:
        line = line.strip()

        # Check for dependency sections
        if line == "[project.dependencies]" or line.startswith("dependencies = ["):
            in_dependencies = True
            in_dev_dependencies = False
            continue
        elif "[project.optional-dependencies" in line or "dev = [" in line:
            in_dependencies = False
            in_dev_dependencies = True
            continue
        elif line.startswith("[") and line != "[":
            in_dependencies = False
            in_dev_dependencies = False

        # Parse dependency lines
        if (in_dependencies or in_dev_dependencies) and line and not line.startswith(
            "#"
        ):
            # Remove quotes and brackets
            line = line.strip('",[]')
            if not line:
                continue

            dep_type = "development" if in_dev_dependencies else "production"

            # Parse package name and version
            if "==" in line:
                package, version = line.split("==", 1)
                dependencies.append(
                    {
                        "package": package.strip(),
                        "version": version.strip(),
                        "type": dep_type,
                    }
                )
            elif ">=" in line:
                package, version = line.split(">=", 1)
                dependencies.append(
                    {
                        "package": package.strip(),
                        "version": f">={version.strip()}",
                        "type": dep_type,
                    }
                )
            else:
                # Package without version
                package = line.split("[")[0].strip()
                if package:
                    dependencies.append(
                        {
                            "package": package,
                            "version": "unspecified",
                            "type": dep_type,
                        }
                    )

    return dependencies


async def get_github_dependencies(
    repo_identifier: str,
    github_token: Optional[str] = None,
) -> Dict[str, Any]:
    """Scan a GitHub repository for its dependencies.

    TOOL_NAME=get_github_dependencies
    DISPLAY_NAME=GitHub Dependency Scanner
    USECASE=Scan and analyze dependencies in a GitHub repository
    INSTRUCTIONS=1. Provide repository identifier (owner/repo or URL), 2. Call function, 3. Receive dependency information
    INPUT_DESCRIPTION=repo_identifier (string): GitHub repo in format 'owner/repo' or full URL. Optional: github_token (string)
    OUTPUT_DESCRIPTION=Dictionary with detected dependency files and parsed dependencies by language/ecosystem
    EXAMPLES=get_github_dependencies("facebook/react"), get_github_dependencies("microsoft/vscode")
    PREREQUISITES=Internet connection to access GitHub API
    RELATED_TOOLS=get_github_repo_stats

    This tool searches for common dependency files (requirements.txt, package.json,
    pyproject.toml, etc.) and parses them to extract dependency information.

    Supported dependency files:
    - Python: requirements.txt, pyproject.toml
    - JavaScript/Node: package.json
    - More formats can be added

    Args:
        repo_identifier: Repository in format "owner/repo" or full GitHub URL
        github_token: Optional GitHub personal access token for higher rate limits

    Returns:
        Dictionary containing dependency information by ecosystem

    Raises:
        ValueError: If repository identifier format is invalid
        httpx.HTTPError: If GitHub API request fails
    """
    try:
        # Parse the repository identifier
        owner, repo_name = parse_repo_identifier(repo_identifier)
        logger.info(f"Scanning dependencies for repository: {owner}/{repo_name}")

        # Setup headers for API requests
        headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "MCP-GitHub-Dependencies-Tool",
        }
        if github_token:
            headers["Authorization"] = f"token {github_token}"

        # Dependency files to search for
        dependency_files = {
            "python": ["requirements.txt", "pyproject.toml"],
            "javascript": ["package.json"],
            "go": ["go.mod"],
            "rust": ["Cargo.toml"],
            "ruby": ["Gemfile"],
        }

        result = {
            "status": "success",
            "repository": f"{owner}/{repo_name}",
            "ecosystems": {},
            "files_found": [],
            "files_not_found": [],
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            for ecosystem, files in dependency_files.items():
                for filename in files:
                    try:
                        # Try to fetch the file
                        file_url = f"{GITHUB_API_BASE}/repos/{owner}/{repo_name}/contents/{filename}"
                        response = await client.get(file_url, headers=headers)

                        if response.status_code == 200:
                            file_data = response.json()
                            result["files_found"].append(filename)

                            # Decode base64 content
                            content = base64.b64decode(file_data["content"]).decode(
                                "utf-8"
                            )

                            # Parse dependencies based on file type
                            dependencies = []
                            if filename == "requirements.txt":
                                dependencies = parse_requirements_txt(content)
                            elif filename == "package.json":
                                dependencies = parse_package_json(content)
                            elif filename == "pyproject.toml":
                                dependencies = parse_pyproject_toml(content)
                            else:
                                # For other file types, just note they exist
                                dependencies = [
                                    {
                                        "note": f"Found {filename} but parsing not yet implemented"
                                    }
                                ]

                            # Add to results
                            if ecosystem not in result["ecosystems"]:
                                result["ecosystems"][ecosystem] = {
                                    "files": [],
                                    "total_dependencies": 0,
                                }

                            result["ecosystems"][ecosystem]["files"].append(
                                {
                                    "filename": filename,
                                    "path": filename,
                                    "url": file_data["html_url"],
                                    "dependencies": dependencies,
                                    "dependency_count": len(dependencies),
                                }
                            )
                            result["ecosystems"][ecosystem]["total_dependencies"] += len(
                                dependencies
                            )

                            logger.info(
                                f"Found and parsed {filename}: {len(dependencies)} dependencies"
                            )

                        elif response.status_code == 404:
                            result["files_not_found"].append(filename)

                    except Exception as e:
                        logger.warning(f"Error fetching {filename}: {e}")
                        continue

            # Add summary
            result["summary"] = {
                "total_ecosystems": len(result["ecosystems"]),
                "total_files": len(result["files_found"]),
                "total_dependencies": sum(
                    eco["total_dependencies"] for eco in result["ecosystems"].values()
                ),
            }

            if not result["files_found"]:
                result["message"] = (
                    "No dependency files found in the repository root. "
                    "The repository may not have standard dependency files or they may be in subdirectories."
                )
            else:
                result["message"] = (
                    f"Successfully scanned {len(result['files_found'])} dependency file(s)"
                )

            logger.info(
                f"Dependency scan complete for {owner}/{repo_name}: {result['summary']}"
            )
            return result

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
        logger.error(f"Unexpected error scanning dependencies: {e}")
        return {
            "status": "error",
            "error": "unexpected_error",
            "message": f"An unexpected error occurred: {str(e)}",
        }

