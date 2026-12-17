"""Unicode project search over immutable editor snapshots. Never evaluate source."""
import io
import json
import subprocess
import sys
import re
import tokenize
from bisect import bisect_right
from fnmatch import fnmatchcase
from typing import NamedTuple
import numpy as np

class Hit(NamedTuple):
    File: str
    Start: int
    End: int
    Line: int
    Column: int
    Preview: str
    Value: str
    Replacement: str

class Options(NamedTuple):
    Query: str
    Replacement: str = ""
    Case: bool = False
    Whole: bool = False
    Regex: bool = False
    Preserve: bool = False
    Filter: str = ""
    Region: str = "All"
    Replace: bool = False
    Multiline: bool = False
    Budget: int = 128

def _Case(Value, Replacement):
    if Value.isupper():
        return Replacement.upper()
    if Value.islower():
        return Replacement.lower()
    if Value.istitle():
        return Replacement.title()
    return Replacement

def _Regions(Text, Lines, Mode):
    Ranges = []
    try:
        for Token in tokenize.generate_tokens(io.StringIO(Text).readline):
            if Token.type==tokenize.COMMENT or Mode=="Code" and Token.type==tokenize.STRING:
                Ranges.append((Lines[Token.start[0]-1]+Token.start[1],Lines[Token.end[0]-1]+Token.end[1]))
    except (tokenize.TokenError,IndentationError,SyntaxError):
        raise ValueError("Finish the incomplete statement before filtering Python tokens.") from None
    return Ranges

# The stdlib engine cannot interrupt a pathological expression in a thread.
# Feed a fixed isolated worker JSON, never executable project text.
_Regex_Worker = """
import json, re, sys
Pattern,Flags,Replacement,Sources,Bounds,Budget = json.load(sys.stdin)
try:
    Compiled = re.compile(Pattern,Flags)
    Result = {}
    for Name,Text in Sources.items():
        Rows = Result[Name] = []
        for Match in Compiled.finditer(Text,*Bounds.get(Name,(0,len(Text)))):
            Value = Match.expand(Replacement)
            Budget -= 1024+4*(len(Value)+Match.end()-Match.start())
            if Budget<0:
                raise ValueError("Search memory budget exceeded. Narrow the search.")
            Rows.append((Match.start(),Match.end(),Value))
    print(json.dumps(Result))
except (ValueError,IndexError,re.error) as Error:
    print(json.dumps(str(Error)))
"""

def _Regex(Sources, Pattern, Replacement, Bounds, Budget):
    Payload = json.dumps([Pattern.pattern,int(Pattern.flags),Replacement,Sources,Bounds or {},Budget])
    try:
        Result = subprocess.run([sys.executable,"-I","-B","-S","-c",_Regex_Worker],input=Payload,
            capture_output=True,encoding="ascii",timeout=2,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    except subprocess.TimeoutExpired:
        raise ValueError("Expression timed out. Narrow the search.") from None
    if Result.returncode:
        raise ValueError("Could not evaluate the expression.")
    Matches = json.loads(Result.stdout)
    if isinstance(Matches,str):
        raise ValueError(Matches)
    return Matches

def _Pattern(Settings):
    Query = Settings.Query
    if Settings.Multiline and not Settings.Regex:
        Query = Query.replace(r"\n","\n")
    Pattern = Query if Settings.Regex else re.escape(Query)
    if Settings.Whole:
        Pattern = r"(?<!\w)(?:"+Pattern+r")(?!\w)"
    try:
        return re.compile(Pattern,re.M | (0 if Settings.Case else re.I))
    except re.error as Error:
        raise ValueError(str(Error)) from None

def _Include(Name, Filter):
    Patterns = [Item.strip().casefold() for Item in Filter.split(",") if Item.strip()]
    Wanted = [Item for Item in Patterns if not Item.startswith("!")]
    return (not Wanted or any(fnmatchcase(Name.casefold(),Item) for Item in Wanted)) and not any(
        fnmatchcase(Name.casefold(),Item[1:]) for Item in Patterns if Item.startswith("!"))

def Search(Sources, Settings, Bounds=None, Cancel=None, Report=None):
    if not Settings.Query:
        return []
    Pattern = _Pattern(Settings)
    Replacement = Settings.Replacement
    if Settings.Multiline and not Settings.Regex:
        Replacement = Replacement.replace(r"\n","\n")
    Result = []
    Sources = {Name:Text for Name,Text in Sources.items() if _Include(Name,Settings.Filter) and (Bounds is None or Name in Bounds)}
    if Report and Settings.Regex:
        Report("Matching expression","",0,len(Sources))
    Budget = Settings.Budget*1048576
    Regex = _Regex(Sources,Pattern,Replacement if Settings.Replace else "",Bounds,Budget) if Settings.Regex else {}
    for Number,(Name,Text) in enumerate(Sources.items()):
        if Cancel and Cancel.is_set():
            return []
        if Report:
            Report("Collecting matches" if Settings.Regex else "Searching",Name,Number,len(Sources))
        First,Last = Bounds.get(Name,(0,len(Text))) if Bounds is not None else (0,len(Text))
        Matches = Regex[Name] if Settings.Regex else ((Item.start(),Item.end(),Replacement) for Item in Pattern.finditer(Text,First,Last))
        Lines = None
        Positions = []
        for Start,End,Updated in Matches:
            if Cancel and Cancel.is_set():
                return []
            if Lines is None:
                Lines = [0]+[Item.end() for Item in re.finditer("\n",Text)]
                Regions = _Regions(Text,Lines,Settings.Region) if Settings.Region!="All" else []
            if Settings.Region!="All":
                At = bisect_right(Regions,(Start,len(Text)))-1
                Inside = At>=0 and Regions[At][1]>Start
                if Settings.Region=="Comments":
                    if not Inside or End>Regions[At][1]:
                        continue
                elif Inside or At+1<len(Regions) and Regions[At+1][0]<End:
                    continue
            Value = Text[Start:End]
            if Settings.Preserve:
                Updated = _Case(Value,Updated)
            Budget -= 1024+4*(len(Value)+len(Updated))
            if Budget<0:
                raise ValueError("Search memory budget exceeded. Narrow the search.")
            Positions.append((Start,End,Value,Updated))
        if not Positions:
            continue
        # Batch line lookups for dense result sets without creating a matrix of characters.
        if len(Positions)>=128:
            Numbers = np.searchsorted(Lines,[Item[0] for Item in Positions],side="right").tolist()
        else:
            Numbers = [bisect_right(Lines,Item[0]) for Item in Positions]
        for Number,(Start,End,Value,Updated) in zip(Numbers,Positions):
            Left = Lines[Number-1]
            Right = Lines[Number]-1 if Number<len(Lines) else len(Text)
            Snippet = Text[max(Left,Start-42):min(Right,Start+116)].strip()
            Result.append(Hit(Name,Start,End,Number,Start-Left,Snippet,Value,Updated))
    if Report:
        Report("Preparing results","",len(Sources),len(Sources))
    return Result

def Replace_Text(Sources, Hits):
    Parts,Ends = {},{}
    for Item in Hits:
        Text = Sources[Item.File]
        Previous = Ends.get(Item.File,0)
        if Item.Start<Previous or Text[Item.Start:Item.End]!=Item.Value:
            raise ValueError("Search results changed. Refresh the preview.")
        Parts.setdefault(Item.File,[]).extend((Text[Previous:Item.Start],Item.Replacement))
        Ends[Item.File] = Item.End
    return {Name:"".join(Items)+Sources[Name][Ends[Name]:] for Name,Items in Parts.items()}
