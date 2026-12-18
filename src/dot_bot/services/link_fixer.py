import logging
import re

import requests

logger = logging.getLogger(__name__)


def _is_valid_link(url: str, timeout: int = 10) -> bool:
    """Checks if the given URL is valid and contains the necessary Open Graph metadata for an embed."""
    headers = {
        # Pretend to be discordbot: https://support.discord.com/hc/en-us/articles/42500550752919-About-Discord-Link-Previews-and-the-Discordbot
        "User-Agent": "Mozilla/5.0 (compatible; Discordbot/2.0; +https://discordapp.com)"
    }

    try:
        # Some embed services redirect to the original domain for users, so disable redirects
        response = requests.get(url, headers=headers, timeout=timeout, allow_redirects=False)

        if response.status_code == 200:
            html_content = response.text

            if _is_valid_open_graph_object(html_content):
                logger.info(f"Valid embed payload found! Status Code: {response.status_code}")
                return True
            else:
                logger.info("URL loaded, but lacks proper Open Graph metadata tags for an embed.")
                return False
        else:
            logger.warning(f"Server returned an error status code: {response.status_code}")
            return False

    except requests.RequestException as e:
        logger.warning(f"Network error trying to fetch the embed: {e}")
        return False


def _is_valid_open_graph_object(html_content):
    """
    Checks if the HTML content contains mandatory Open Graph metadata tags.
    https://ogp.me/
    """
    return (
        '<meta property="og:title"' in html_content
        and '<meta property="og:type"' in html_content
        and '<meta property="og:image"' in html_content
        and '<meta property="og:url"' in html_content
    )


class LinkFixer:
    def __init__(self, name: str, original_domain: str, replacement_domains: list):
        self.name = name
        self.original_domain = original_domain
        self.replacement_domain = replacement_domains
        self.regex = rf"(https?://(?:[\w-]+\.)?{re.escape(original_domain)}[^\s|]+)"

    def replace_all_links(self, text: str) -> list:
        """
        Finds all links in the text that contain the original domain and replaces each one with the first valid replacement. Returns a list of replaced links.
        """
        if self.original_domain not in text:
            return []

        matches = re.findall(self.regex, text)
        results = []
        for match in matches:
            if (replaced_link := self._replace_matched_link(match)) is not None:
                if re.search(rf"\|\|[^\|]*{re.escape(match)}[^\|]*\|\|", text):
                    # Add spaces around the link to prevent Discord from including | in the link itself when it's inside spoiler tags
                    replaced_link = f"|| {replaced_link} ||"
                results.append(replaced_link)

        return results

    def replace_link(self, link: str) -> str | None:
        """
        Replaces the original domain in a single link with the replacement domain, and returns first valid replacement link or None if no valid replacement is found.
        """
        if re.fullmatch(self.regex, link) is None:
            return None

        return self._replace_matched_link(link)

    def _replace_matched_link(self, link: str) -> str | None:
        for replacement_domain in self.replacement_domain:
            replaced_link = link.replace(self.original_domain, replacement_domain)

            if _is_valid_link(replaced_link):
                logger.info(f"Replaced link {link} with {replaced_link} for {self.name}.")
                return replaced_link
            else:
                logger.warning(
                    f"Replaced link {replaced_link} for {self.name} is not valid. Trying next replacement domain."
                )

        return None
