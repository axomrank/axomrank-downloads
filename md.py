"""Tiny Markdown to HTML for the syllabus notes: headings, nested lists, tables, rules, code fences, bold, italic, links."""
import html, re

def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"<em>\1</em>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" rel="noopener">\1</a>', s)

def render(md):
    out, lines, i = [], md.splitlines(), 0
    stack = []  # open list indents
    def close(to=-1):
        while stack and stack[-1] > to: stack.pop(); out.append("</li></ul>")
    while i < len(lines):
        ln = lines[i]; s = ln.strip()
        m = re.match(r"^(\s*)[*\-+] (.*)", ln)
        if m:
            ind = len(m.group(1).replace("\t", "  "))
            if not stack or ind > stack[-1]: stack.append(ind); out.append("<ul><li>")
            else:
                close(ind)
                if stack and stack[-1] == ind: out.append("</li><li>")
                else: stack.append(ind); out.append("<ul><li>")
            out.append(inline(m.group(2))); i += 1; continue
        if s and stack and ln.startswith(" "): out.append(" " + inline(s)); i += 1; continue
        close()
        if s.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith("```"): j += 1
            out.append("<pre>" + html.escape("\n".join(lines[i+1:j])) + "</pre>"); i = j + 1; continue
        if h := re.match(r"^(#{1,6})\s+(.*)", s):
            n = min(len(h.group(1)) + 1, 4); out.append(f"<h{n}>{inline(h.group(2))}</h{n}>")
        elif re.fullmatch(r"-{3,}|\*{3,}", s): out.append("<hr>")
        elif s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"): rows.append(lines[i].strip().strip("|").split("|")); i += 1
            body = [r for r in rows if not all(re.fullmatch(r"\s*:?-+:?\s*", c) for c in r)]
            t = "<div class=\"table\"><table><thead><tr>" + "".join(f"<th>{inline(c.strip())}</th>" for c in body[0]) + "</tr></thead><tbody>"
            t += "".join("<tr>" + "".join(f"<td>{inline(c.strip())}</td>" for c in r) + "</tr>" for r in body[1:])
            out.append(t + "</tbody></table></div>"); continue
        elif s:
            para = [s]
            while i + 1 < len(lines) and lines[i+1].strip() and not re.match(r"^\s*([*\-+] |#|\||```|-{3,})", lines[i+1]): i += 1; para.append(lines[i].strip())
            out.append("<p>" + inline(" ".join(para)) + "</p>")
        i += 1
    close()
    return "\n".join(out)
