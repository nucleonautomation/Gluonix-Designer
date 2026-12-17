"""Token roles shared by native and browser Code controls. Never execute the buffer."""

import builtins
import io
import re
import tokenize

_Builtins = frozenset(Name for Name in dir(builtins) if not Name.startswith("_"))
_Strings = {tokenize.STRING, *(getattr(tokenize, Name, -1) for Name in (
    "FSTRING_START", "FSTRING_MIDDLE", "FSTRING_END", "TSTRING_START", "TSTRING_MIDDLE", "TSTRING_END",
))}
_Roles = {tokenize.COMMENT: 1, tokenize.NUMBER: 2, **dict.fromkeys(_Strings, 3)}
_Call = re.compile(r"[ \t]*\(")

# Style numbers are local to each lexer. Applying other lexers' themes would overwrite them.
Python_Styles = (1, 2, 3, 4, 5, 11, 6, 7, 8, 9, 14, 15, 16, 17, 18)

def _Name_Role(Token, Previous, Keywords):
    Word = Token.string
    if Previous == "class":
        return 9
    if Previous == "def":
        return 10
    if Word in ("None", "True", "False"):
        return 15
    if Word in Keywords or (Word in ("match", "case") and not Token.line[:Token.start[1]].strip()
                            and Token.line.rstrip().endswith(":")):
        return 5
    if Word in ("self", "cls"):
        return 14
    if Previous != "." and Word in _Builtins:
        return 11
    if _Call.match(Token.line, Token.end[1]):
        return 12
    return None

def Python_Spans(Text, Keywords):
    # Keep tokenizer positions in characters until the toolkit boundary.
    Stream = io.StringIO(Text)
    Offset = 0
    while Stream.tell() < len(Text):
        Start = Stream.tell()
        Previous = None
        Decorator = False
        Last = (1, 0)
        try:
            for Token in tokenize.generate_tokens(Stream.readline):
                Role = _Roles.get(Token.type)
                if Token.type == tokenize.NAME:
                    Role = 13 if Decorator else _Name_Role(Token, Previous, Keywords)
                elif Token.string == "@" and not Token.line[:Token.start[1]].strip():
                    Decorator = True
                    Role = 13
                elif Token.string != ".":
                    Decorator = False
                    if Token.type == tokenize.ERRORTOKEN and Token.string in ("'", '"'):
                        Role = 3
                Previous = Token.string
                if Role and Token.string:
                    Last = Token.end
                    yield Role, (Offset + Token.start[0], Token.start[1]), (Offset + Token.end[0], Token.end[1])
            return
        except tokenize.TokenError as Error:
            # The C tokenizer reports one-based columns for unfinished strings.
            Message, (Row, Column) = Error.args
            if "string" in Message:
                Row, Column = max(Last, (Row, Column - int(hasattr(tokenize, "FSTRING_START"))))
                Row += Offset
                Lines = Text.split("\n")
                if Row > len(Lines):
                    return
                End = len(Lines) if "multi-line" in Message or "triple-quoted" in Message else Row
                if (Row, Column) < (End, len(Lines[End - 1])):
                    yield 3, (Row, Column), (End, len(Lines[End - 1]))
                if End == Row and Stream.tell() > Start:
                    Offset += Text.count("\n", Start, Stream.tell())
                    continue
            return
        except (SyntaxError, ValueError):
            # Keep later definitions readable after a bad indentation.
            if Stream.tell() <= Start:
                return
            Offset += Text.count("\n", Start, Stream.tell())

def Python_Ranges(Text, Keywords):
    Starts = [0]
    for Match in re.finditer("\n", Text):
        Starts.append(Match.end())
    for Role, (Line, Column), (End_Line, End_Column) in Python_Spans(Text, Keywords):
        yield Role, Starts[Line - 1] + Column, Starts[End_Line - 1] + End_Column

_Pattern = re.compile(
    r"""(?P<comment>/\*[\s\S]*?\*/|//[^\n]*|<!--[\s\S]*?-->)|(?P<string>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|"""
    + r"""`(?:\\.|[^`\\])*`)|(?P<number>\b\d+(?:\.\d+)?(?:[Ee][+-]?\d+)?)|(?P<word>\b[a-zA-Z_][\w-]*)"""
)
_Property = re.compile(r"\s*:")

def Other_Ranges(Text, Keywords, Language):
    # Emit disjoint ranges so a property's style cannot be hidden by a string span.
    for Match in _Pattern.finditer(Text):
        Value = Match[0]
        Start, End = Match.span()
        if Match.lastgroup == "word":
            if Language == "HTML":
                Open = Text.rfind("<", 0, Start)
                if Open <= Text.rfind(">", 0, Start):
                    continue
                Role = 5 if not Text[Open + 1:Start].strip("/") else 6
            elif Value in Keywords or Language == "CSS":
                Role = 5
            else:
                continue
        elif Match.lastgroup == "string":
            Role = 4 if Value.startswith("'") or (Language == "JSON" and _Property.match(Text, End)) else 3
        elif Match.lastgroup == "number":
            Role = 2
        else:
            Role = 1
        yield Role, Start, End
