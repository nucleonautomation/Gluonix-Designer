"""Generate independent, linked HTML topics and one local search index."""

import ast
import json
import re
import shutil
import subprocess
import sys
from html import escape as Escape
from html import unescape
from pathlib import Path
from textwrap import indent

import markdown

Root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Root))
from Docs.Components import Components
from Lib.L_Project import Widget_Kinds
from Lib.L_Version import Version

Source = Root / "Docs"
Theme = Source / "Theme"
Sections = ("Designer", "Runtime", "Python UI", "UI reference")

def _Inspect(Backend):
    # Backend selection is process-wide in UI.
    return json.loads(subprocess.check_output([sys.executable, "-B", str(Source / "Inspect_UI.py"), Backend]))

def _Plain(Text):
    return " ".join(unescape(re.sub("<[^>]*>", " ", Text)).split())

def _Topic(Key, Title, Section, Group, Body, Summary):
    Filename = "index.html" if Key == "home" else "html/" + Key + ".html"
    return dict(Key=Key, Title=Title, Section=Section, Group=Group, Body=Body, Summary=Summary, File=Filename)

def _Guides():
    for File in sorted((Source / "Guides").glob("*.md")):
        Key = File.stem.split("_", 1)[1].lower().replace("_", "-")
        Heading, Content = File.read_text(encoding="utf-8-sig").split("\n", 1)
        Section, Group, Title = Heading.removeprefix("# ").split(" | ")
        Content = Content.replace("{{Version}}", Version)
        for Code in re.findall(r"\x60{3}python\n(.*?)\n\x60{3}", Content, re.S):
            ast.parse(Code, filename=File.name)
        Content = re.sub(
            r"\]\(\d+_([A-Za-z_]+)\.md\)", lambda Link: "](#" + Link[1].lower().replace("_", "-") + ")", Content
        )
        Content = re.sub(r"\]\(\.\./\.\./Help/html/([a-z_-]+)\.html\)", r"](#\1)", Content)
        Content = Content.replace("](../Images/", "](")
        Body = markdown.markdown(Content, extensions=["tables", "fenced_code", "sane_lists", "toc"])
        yield _Topic(Key, Title, Section, Group, Body, _Plain(Body.split("</p>")[0]))

def _Example(Body):
    Code = (
        'import UI\n\nRoot = UI.GUI(Base="TK", Title="Gluonix", Width=600, Height=380,\n'
        '              IP="127.0.0.1", Port=0, HTTPS=False)\n\ndef _Build():\n'
        + indent(Body, "    ")
        + "\n\nRoot.Page(_Build)\nRoot.Start()"
    )
    ast.parse(Code)
    return Code

def _Reference(Name, Details, Group, TK, WB, Notes, Search):
    Summary, Advice, Example = Details
    Key = "ui-" + Name.lower()
    Kind = "Toolbox and Python" if Name in Widget_Kinds else "Python"
    Parts = [
        f'<p class="lead">{Escape(Summary)}</p><p>{Escape(Advice)}</p>',
        f'<h2 id="constructor">Constructor</h2><span class="badge">{Kind}</span>',
        f"<pre><code>UI.{Name}{Escape(TK['constructor'])}</code></pre>",
        '<h2 id="example">Working example</h2>',
        f'<pre><code class="language-python">{Escape(_Example(Example))}</code></pre>',
        '<p>Change Base to WB for a browser session. <a href="#direct">Python setup</a></p>',
        '<div class="filters"><input id="member" type="search" aria-label="Filter methods and options" placeholder="Filter methods and options">',
        '<button data-mode="TK" aria-pressed="true">TK</button><button data-mode="WB" aria-pressed="false">WB</button></div>',
        '<small id="count" role="status"></small>',
    ]
    for Category, Heading in (("methods", "Methods"), ("config", "Configuration")):
        Left, Right = TK[Category], WB[Category]
        if not Left and not Right:
            continue
        Parts.append(f'<h2 id="{Category}">{Heading}</h2>')
        if Category == "config":
            Parts.append(
                "<p>Constructor and Config keywords with their initial values. Toolbox presets can override these defaults.</p>"
            )
        for Member in sorted(Left.keys() | Right.keys(), key=str.casefold):
            Label = Name + "." + Member
            Note = Notes[Category].get(Label, Notes[Category].get(Member, ""))
            Anchor = Category + "-" + Member
            Modes = [Mode for Mode, Data in (("TK", Left), ("WB", Right)) if Member in Data]
            Search.append([Label, Key, Anchor, Note or Summary, "".join(Modes)])
            Parts.append(f'<section class="member" id="{Anchor}" data-for="{" ".join(Modes)}">')
            Parts.append(f'<a class="hash" aria-label="Link to {Member}" href="#{Anchor}">#</a>')
            for Mode, Data in (("TK", Left), ("WB", Right)):
                if Member not in Data or Mode == "WB" and Left.get(Member) == Right.get(Member):
                    continue
                Both = Left.get(Member) == Right.get(Member)
                Value = Data[Member]
                Signature, Origin = (
                    (Value[0], "From " + Value[1]) if Category == "methods" else (" = " + Value, "Default")
                )
                Target = "TK WB" if Both else Mode
                Parts.append(
                    f'<div data-for="{Target}"><code><b>{Member}</b>{Escape(Signature)}</code><small>{Escape(Origin)} · {Target}</small></div>'
                )
            if Note:
                Parts.append(f"<p>{Escape(Note)}</p>")
            Parts.append("</section>")
    return _Topic(Key, "UI." + Name, "UI reference", Group, "\n".join(Parts), Summary)

def _Home():
    Cards = [
        ("counter", "Build a counter", "Start with a blank screen and connect your first event."),
        ("callbacks", "Write application logic", "Manage state, switch screens and handle input."),
        ("direct", "Start with Python", "Use the UI library directly in a Python script."),
        ("reference", "Look up a class", "Find settings, signatures and examples for TK and WB."),
    ]
    Links = "".join(
        f'<a href="#{Key}"><span>0{Index}</span><strong>{Title}</strong><p>{Detail}</p></a>'
        for Index, (Key, Title, Detail) in enumerate(Cards, 1)
    )
    return (
        '<p class="lead">Design one Python application for the desktop and the browser. Start with the visual editor or write the interface directly in Python.</p>'
        '<div class="hero"><div><small>QUICK START</small><h2 id="tour">Try the water tracker</h2>'
        "<p>Edit a button, explore its Python handler and run the same project in both modes.</p>"
        '<a class="action" href="#tour">Tour the workspace →</a></div>'
        '<img src="workspace.png" alt="The water tracker open in Gluonix Designer"></div>'
        '<h2 id="paths">Choose a starting point</h2><div class="cards">' + Links + "</div>"
        '<p>Coming from an older release? <a href="#migration">See the migration guide</a>.</p>'
    )

def _Render(Page, Pages, Template, Index):
    Prefix = "" if Index == 0 else "../"
    Section = Page["Section"]
    def _Link(Target, Label, Active=False):
        Marker = ' aria-current="page"' if Active else ""
        return f'<a href="{Prefix}{Target["File"]}"{Marker}>{Escape(Label)}</a>'
    Tabs, Sidebar = [], []
    for Item in Sections:
        First = next(P for P in Pages if P["Section"] == Item)
        Tabs.append(_Link(First, Item, Item == Section))
    Group = ""
    for Item in Pages:
        if Item["Section"] != Section:
            continue
        if Item["Group"] != Group:
            Group = Item["Group"]
            Sidebar.append(f"<h3>{Escape(Group)}</h3>")
        Sidebar.append(_Link(Item, Item["Title"].removeprefix("UI."), Item == Page))
    Lookup = {P["Key"]: P for P in Pages}
    Body = Page["Body"]
    if Index == 0:
        Body = _Home() + Body[Body.index('<h2 id="find-an-answer"') :]
    def _Href(Match):
        Key = Match[1]
        return 'href="' + Prefix + Lookup[Key]["File"] + '"' if Key in Lookup else Match[0]
    Body = re.sub(r'href="#([^"]+)"', _Href, Body)
    Body = re.sub(r'src="([^"]+)"', lambda M: 'src="' + Prefix + "assets/images/" + M[1] + '"', Body)
    Body = Body.replace("<table>", '<div class="table"><table>').replace("</table>", "</table></div>")
    Headings = re.findall(r'<h2 id="([^"]+)">([^<]+)</h2>', Body)
    Outline = "".join(f'<a href="#{Key}">{Label}</a>' for Key, Label in Headings)
    Previous = _Link(Pages[Index - 1], "←  " + Pages[Index - 1]["Title"]) if Index else ""
    Next = _Link(Pages[Index + 1], Pages[Index + 1]["Title"] + "  →") if Index + 1 < len(Pages) else ""
    Values = dict(
        Title=Escape(Page["Title"]),
        Section=Section,
        Group=Escape(Page["Group"]),
        Prefix=Prefix,
        Version=Version,
        Sidebar="".join(Sidebar),
        Tabs="".join(Tabs),
        Body=Body,
        Outline=Outline,
        Previous=Previous,
        Next=Next,
    )
    return re.sub(r"@@(\w+)@@", lambda M: Values[M[1]], Template)

def Build(Output):
    # A fresh destination prevents retired articles from leaking into a release.
    TK, WB = _Inspect("TK"), _Inspect("WB")
    Notes = json.loads((Source / "Notes.json").read_text(encoding="utf-8-sig"))
    Pages = list(_Guides())
    Members = []
    if set(TK) != set(WB) or set(TK) != {Key for Group in Components.values() for Key in Group}:
        raise ValueError("Update Docs/Components.py to match the public UI classes.")
    for Group, Items in Components.items():
        for Key, Details in Items.items():
            Pages.append(_Reference(Key, Details, Group, TK[Key], WB[Key], Notes, Members))
    if len({P["Key"] for P in Pages}) != len(Pages):
        raise ValueError("Duplicate help topic")
    (Output / "html").mkdir(parents=True, exist_ok=True)
    Assets = Output / "assets"
    Assets.mkdir(exist_ok=True)
    (Assets / "images").mkdir(exist_ok=True)
    for Image in (Source / "Images").glob("*.png"):
        shutil.copyfile(Image, Assets / "images" / Image.name)
    for File in ("Manual.css", "Manual.js"):
        shutil.copyfile(Theme / File, Assets / File)
    Template = (Theme / "Page.html").read_text(encoding="utf-8-sig")
    Topics = {}
    for Index, Page in enumerate(Pages):
        HTML = _Render(Page, Pages, Template, Index)
        (Output / Page["File"]).write_text(HTML, encoding="utf-8", newline="\n")
        Words = _Plain(Page["Body"]) if not Page["Key"].startswith("ui-") else Page["Group"]
        Topics[Page["Key"]] = [Page["Title"], Page["File"], Page["Section"], Page["Summary"], Words]
    Data = json.dumps(dict(Topics=Topics, Members=Members), ensure_ascii=False, separators=(",", ":"))
    (Assets / "Search.js").write_text("const Manual_Index = " + Data + ";\n", encoding="utf-8", newline="\n")
    print(f"Help {Version} | {len(Pages)} pages | {len(TK)} UI classes | {len(Members)} members")

if __name__ == "__main__":
    Build(Root / "Help")
