# Finito — վերջավոր ավտոմատների նկարագրման լեզու

**Finito**-ն փոքր լեզու է դետերմինացված վերջավոր ավտոմատների նկարագրման համար
և այդ լեզվի ինտերպրետատոր՝ գրված Python-ով (առանց արտաքին կախվածությունների)։

## Խնդրի սահմանումը

Կառուցել (դետերմինացված) վերջավոր ավտոմատների նկարագրության լեզու և այդ լեզվի
ինտերպրետատոր։ Լեզուն պետք է հնարավորություն տա նույն ֆայլում սահմանել մի քանի
վերջավոր ավտոմատներ՝ ամեն մեկին տալով իր անունը, և սահմանված ավտոմատով
«ճանաչել» տրված տողը։ Լրացուցիչ՝ իրականացնել նաև ձևափոխող ավտոմատը
(`Modifier`), որը ստանում է ժապավենի սկզբնական պարունակությունը, ձևափոխում է այն,
իսկ արդյունքի վրա կարելի է աշխատեցնել ճանաչող ավտոմատ (`Recognizer`)։

## Լեզվի օրինակ

```
# Զույգ թվով զրոներ պարունակող երկուական տողեր
Recognizer EvenZeros {
    states: even, odd;
    start:  even;
    accept: even;

    even -- '0' -> odd;
    even -- '1' -> even;
    odd  -- '0' -> even;
    odd  -- '1' -> odd;
}

# Շրջում է բոլոր բիթերը (Mealy մեքենա)
Modifier Invert {
    states: s;
    start:  s;

    s -- '0' / '1' -> s;
    s -- '1' / '0' -> s;
}

run EvenZeros on "1001";          # EvenZeros: accepted '1001'
run Invert on "0110";             # Invert: '0110' -> '1001'
run Invert, EvenZeros on "0110";  # կոնվեյեր՝ նախ ձևափոխել, հետո ճանաչել
```

* `Recognizer`-ը ունի `accept` վիճակներ և ընդունում է տողը, եթե այն ամբողջությամբ
  կարդալուց հետո գտնվում է ընդունող վիճակում։ Եթե որևէ նիշի համար անցում չկա՝ տողը
  մերժվում է։
* `Modifier`-ը `accept` չունի. ամեն անցում `'մուտք' / "ելք"` տեսքի է, որտեղ ելքը
  կարող է լինել ցանկացած երկարության տող (այդ թվում դատարկ՝ `""`, այսինքն՝ ջնջել)։
  Եթե անցում չկա՝ դա կատարման սխալ է։
* `run A, B, C on "տող";`՝ ժապավենը հաջորդաբար անցնում է ավտոմատների միջով։
  `Recognizer`-ը կարող է լինել միայն վերջինը, քանի որ նոր ժապավեն չի արտադրում։

## Քերականություն (EBNF)

```
program     = { automaton | run } ;
automaton   = ( "Recognizer" | "Modifier" ) IDENT "{" body "}" ;
body        = "states" ":" idlist ";"
              "start"  ":" IDENT  ";"
              [ "accept" ":" idlist ";" ]
              { transition } ;
idlist      = IDENT { "," IDENT } ;
transition  = IDENT "--" STRING [ "/" STRING ] "->" IDENT ";" ;
run         = "run" IDENT { "," IDENT } "on" STRING ";" ;
```

Տողերը գրվում են `'...'` կամ `"..."` չակերտներում, աջակցվում են `\n \t \\ \' \"`
էկրանավորումները։ Մեկնաբանությունը սկսվում է `#`-ով։ Ծառայողական բառերը
(`Recognizer Modifier states start accept run on`) չեն կարող օգտագործվել որպես անուն։

## Գործարկում

```sh
python3 -m finito examples/binary.fa          # կատարել
python3 -m finito --trace examples/binary.fa  # ցույց տալ ամեն անցումը
python3 -m finito --dot examples/binary.fa    # Graphviz DOT գրաֆ
python3 -m finito --dot examples/binary.fa > g.dot && dot -Tpng -O g.dot
python3 -m unittest discover -s tests         # թեսթեր
```

Սխալների դեպքում արտածվում են բոլոր հայտնաբերված սխալները՝ տող:սյուն դիրքով, և
ծրագիրը չի կատարվում (տե՛ս `examples/errors.fa`).

```
examples/errors.fa:8:10: error: nondeterministic: transition from 'a' on '0' already defined at 7:10
examples/errors.fa:9:10: error: input symbol 'xy' must be exactly one character
examples/errors.fa:3:22: warning: state 'unused' is unreachable from start
```

## Իրականացումը

| Փուլ | Ֆայլ | Ինչ է անում |
|---|---|---|
| Բառային վերլուծություն | `finito/lexer.py` | Տեքստը վերածում է թոքենների (`IDENT`, `STRING`, `KEYWORD`, `--`, `->`, …)՝ պահելով տող/սյուն դիրքը։ |
| Շարահյուսական վերլուծություն | `finito/parser.py` | Ռեկուրսիվ վայրէջքի պարսեր՝ վերը բերված քերականությամբ. կառուցում է AST (`finito/ast.py`)։ |
| Իմաստային ստուգում | `finito/checker.py` | Ստուգում է վիճակների հայտարարված լինելը, դետերմինացվածությունը (չկան կրկնվող `(վիճակ, նիշ)` զույգեր), `Recognizer`/`Modifier`-ի կանոնները, `run`-ի ճշտությունը. զգուշացնում է անհասանելի վիճակների մասին։ Հավաքում է *բոլոր* սխալները, ոչ միայն առաջինը։ |
| Ինտերպրետացիա | `finito/interpreter.py` | AST-ից կառուցում է անցումների աղյուսակ `{(վիճակ, նիշ): (նոր վիճակ, ելք)}` և քայլ առ քայլ կատարում։ |
| Տրանսլյացիա | `finito/dot.py` | Ավտոմատները թարգմանում է Graphviz DOT լեզվի։ |
| CLI | `finito/__main__.py` | `--trace`, `--dot` դրոշներ, ելքի կոդեր։ |

Փաթեթի կառուցվածքը.

```
finito/
├── finito/          # իրականացումը
├── examples/        # binary.fa, integer.fa, errors.fa
├── tests/           # unittest թեսթեր (բոլոր փուլերի համար)
└── README.md
```
