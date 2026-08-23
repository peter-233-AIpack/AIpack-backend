import os
import re

def update_image_urls(path, replace_dict):
    """
    Updates image URLs in Markdown files by replacing base URLs according to the replace_dict.

    Args:
        path (str): Path to a directory or a .md file. If directory, processes all .md files.
        replace_dict (dict): Dictionary mapping old base URLs to new base URLs (e.g., {'https://baseurl1/': 'https://baseurl2/'})
    """
    if os.path.isdir(path):
        if os.path.basename(path).startswith('.'):
            target_files = []
        else:
            target_files = []
            for root, dirs, files in os.walk(path):
                # Ignore hidden directories
                dirs[:] = [d for d in dirs if not d.startswith('.')]
                # Collect non-hidden .md files
                for file in files:
                    if not file.startswith('.') and file.endswith('.md'):
                        target_files.append(os.path.join(root, file))
    else:
        if not os.path.basename(path).startswith('.') and path.endswith('.md'):
            target_files = [path]
        else:
            raise ValueError("File must be a non-hidden .md file")

    for file_path in target_files:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Find image URLs in Markdown ![alt](url) and <img src="url"> tags
        md_images = re.findall(r'!\[.*?\]\((.*?)\)', content)
        img_tags = re.findall(r'<img[^>]*src=\"([^\"]*)\"', content, re.IGNORECASE)

        # Combine and deduplicate URLs
        image_urls = set(md_images + img_tags)

        for url in image_urls:
            if url and (url.startswith('http://') or url.startswith('https://')):
                # Match base URL like https://baseurl1/
                match = re.match(r'(https?://[^/]+/)', url)
                if match:
                    old_base = match.group(1)
                    if old_base in replace_dict:
                        new_base_with_slash = replace_dict[old_base].rstrip('/') + '/'
                        new_url = url.replace(old_base, new_base_with_slash, 1)
                        content = content.replace(url, new_url)

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)

def main():
    replace_dict = {
        r'https://direct-1330865413.cos.ap-beijing.myqcloud.com/': r'https://aipack-direct-1330865413.cos.ap-beijing.myqcloud.com/',
    }
    update_image_urls(
        r'D:\Documents\Obsidian\personal-knowledge-database',
        replace_dict
    )

if __name__ == '__main__':
    main()
