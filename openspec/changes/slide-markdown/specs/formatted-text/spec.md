## ADDED Requirements

### Requirement: Formatted slide text

The player and the private preview SHALL show the text of a slide with the headings, lists and
paragraphs that can be recognized in it. They MUST NOT drop words. The stored text MUST NOT change.

#### Scenario: Nested bullets
- **WHEN** a slide has two kinds of bullets, some on a line of their own
- **THEN** it shows one list with an inner list, without the broken symbols

#### Scenario: Wrapped item
- **WHEN** a list item runs over two lines of the slide
- **THEN** it is shown as one item that wraps with the column

#### Scenario: Not a list
- **WHEN** a slide starts with “2. Schritt” or contains the date “1. Juni 2022”
- **THEN** these stay ordinary text

#### Scenario: Nothing recognized
- **WHEN** the structure is unclear
- **THEN** the lines are shown as they are

#### Scenario: Markdown characters on a slide
- **WHEN** a slide shows `**x**`
- **THEN** the text shows the same characters

### Requirement: Markdown in the description

The description of a talk SHALL be shown as Markdown: headings, emphasis, lists, quotes, code and
links. Line breaks SHALL be kept, and the form SHALL mention Markdown.

#### Scenario: Existing description
- **WHEN** a description without Markdown has line breaks and “Nutzer*innen”
- **THEN** it looks as before

#### Scenario: Foreign HTML
- **WHEN** a description contains HTML or a link with `javascript:`
- **THEN** it is shown as text and nothing is executed or loaded
