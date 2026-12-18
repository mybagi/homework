% Ordered journal references. The names in the database remain unabridged.
% For the two group bylines, the full member lists are bibliographic metadata.
ENTRY
  { author title journal volume number pages year doi url }
  {}
  {}

INTEGERS { i n limit count }
STRINGS { names person }

FUNCTION {not} { { #0 } { #1 } if$ }
FUNCTION {or} { { pop$ #1 } 'skip$ if$ }
FUNCTION {init} { #0 'count := }
FUNCTION {advance} { count #1 + 'count := }
FUNCTION {start}
{ "\providecommand{\href}[2]{#2}" write$ newline$
  "\begin{thebibliography}{" count int.to.str$ * "}" * write$ newline$
}
FUNCTION {finish}
{ "\end{thebibliography}" write$ newline$ }

FUNCTION {byline}
{ author num.names$ 'n :=
  n #6 > { #3 } { n } if$ 'limit :=
  #1 'i :=
  "" 'names :=
  { i limit > not }
  { author i "{ff }{vv }{ll}{, jj}" format.name$ 'person :=
    i #1 >
      { i n =
          { n #2 = { " and " } { ", and " } if$ }
          { ", " }
        if$
        names swap$ * 'names :=
      }
      'skip$
    if$
    names person * 'names :=
    i #1 + 'i :=
  }
  while$
  n #6 > { names ", et al." * 'names := } 'skip$ if$
  names
}

FUNCTION {display.names}
{ cite$ "The2020Gtex" =
  cite$ "The2022Tabula" = or
    { author #1 "{ll}" format.name$ }
    { byline }
  if$
}

FUNCTION {article}
{ newline$
  "\bibitem{" cite$ * "}" * write$ newline$
  display.names 'names :=
  "{" names * "}" * write$
  names add.period$ names = 'skip$ { "." write$ } if$ newline$
  "\newblock " write$
  "{" title * "}." * write$ newline$
  "\newblock \textit{" journal * "}, " * write$
  "{" volume * "}" * write$
  number empty$ 'skip$ { "({" number * "})" * write$ } if$
  ":{" pages * "}, " * write$
  "{" year * "}." * write$ newline$
  "\newblock \href{" url * "}{doi:" * doi * "}." * write$ newline$
}
READ
EXECUTE {init}
ITERATE {advance}
EXECUTE {start}
ITERATE {call.type$}
EXECUTE {finish}
