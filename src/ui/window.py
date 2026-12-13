import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
from pathlib import Path
from ..services.search_service import search, enrich_results
from ..utils.validations import QueryValidationError

# ==============================================================
# =======  window settings =====================================
# ==============================================================
PATH_DIR= Path(__file__).resolve().parent.parent
# LOGO_URL= f"{PATH_DIR}/assets/images/logo.png"
FONT= "Segoe UI"
WINDOW_SIZE= "1100x700"
TITLE= "Houses of the Oireachtas - Semantic Search"
TITLE_BG= "#444444"
TITLE_FG= "#FFFFFF"
DESCRIPTION= "Explore debates from the 34th Dáil of the Irish Parliament. Ask a question in your own words."
DESCRIPTION_BG= "#F4F2EA"
DESCRIPTION_FG= "#545557"
BG= "#F4F2EA"
FG= "#4F4F4F"
C2= "#B0943A"
SEARCH_FRAME_BG= "#F4F2EA"
SEARCH_ERROR= "#D32F2F"
SEARCH_BUTTON_BG= "#B0943A"
SEARCH_BUTTON_FG= "#F4F2EA"
SEARCH_PLACEHOLDER= "What would you like to know about Ireland today?"
C4= "#4F4F4F"
TABLE_BG= "#FFFFFF"
TABLE_FG= "#4F4F4F"
TABLE_HEADER_BG= "#545557"
TABLE_HEADER_FG= "#EFECE1"
TABLE_ZEBRA_BG= "#F2F2F2"

SIMILARITY_HIGH= 0.96
SIMILARITY_HIGH_FG= "#1B912F"
SIMILARITY_MED= 0.90
SIMILARITY_MED_FG= "#BCB808"
SIMILARITY_LOW= 0.85
SIMILARITY_LOW_FG= "#DC700E"
SIMILARITY_NONE= "#7B7B7B"

FOOTER= "Msc in AI | PAI | Fara - Héctor - Fernanda | (Dic 2026)"
FOOTER_FG= "#FCFCFA"
FOOTER_BG= "#444444"

DOCUMENT_MAX_LENGTH = 100
MAX_MEMBERS_VOTE = 20
MEMBERS_YES_BG = "#83C937"
MEMBERS_NO_BG = "#EB5F5E"
MEMBERS_ABS_BG ="#CBCBCB"

# ==============================================================
# =======  functions============================================
# ==============================================================


#TODO: GET INFO FROM METADATA (ADD IN MODEL TRAINING) CHECK ENRICHEMENT RESULT WITH MONGODB
def display_member_labels(parent, title, members, color, row_bg):

    tk.Label(
        parent,
        text=title,
        font=(FONT, 10),
        bg=row_bg,
        anchor="w"
    ).pack(fill="x", padx=10, pady=(5, 3))

    members_frame = tk.Frame(parent, bg=row_bg)
    # members_frame.pack(fill="x", expand=True, padx=10, pady=(0, 5))
    members_frame.pack(fill="x", padx=10, pady=(0, 5))

    cols = 8
    
    for col in range(cols):
        members_frame.columnconfigure(col, weight=1, uniform="members")

    if not members:
        tk.Label(
            members_frame,
            text="No members",
            font=(FONT, 8),
            fg="#808080",
            bg=row_bg
        ).pack(side="left")

        return

    # Display only the first MAX_MEMBERS_VOTE members
    for index, member_name in enumerate(members[:MAX_MEMBERS_VOTE]):

        tk.Label(
            members_frame,
            text=member_name,
            font=(FONT, 9),
            bg=color,
            fg="#FFFFFF",
            padx=8,
            pady=4,
            wraplength=140
        ).grid(
            row=index // cols,
            column=index % cols,
            padx=(0, 4),
            pady=2,
            sticky="ew"
        )

    if len(members) > MAX_MEMBERS_VOTE:
        _row = len(members)//cols

        tk.Label(
            members_frame,
            text=f"+{len(members) - MAX_MEMBERS_VOTE} more",
            font=(FONT, 8),
            fg="#808080",
            bg=row_bg
        ).grid(row=_row + 1, column=0, sticky="w")


def display_results(results):

    # Clear table before display results
    for content in table_frame.winfo_children():
        content.destroy()

    # Update text in result count label
    if len(results) == 0:
        results_count.config(
            text="We couldn't find any relevant results for your question. Please try asking in a different way."
        )
    else:
        results_count.config(text=f"{len(results)} results found")

    headers = ["#", "Detail", "% Similarity"]

    # Add table headers
    for col, header in enumerate(headers):

        label = tk.Label(
            table_frame,
            text=header,
            bg=TABLE_HEADER_BG,
            fg=TABLE_HEADER_FG,
            font=(FONT, 11, "bold"),
            padx=15,
            pady=12
        )

        label.grid(row=0, column=col, sticky="nsew")

    # Add results
    for index, result in enumerate(results):

        row = index + 1
        row_bg = TABLE_BG if index % 2 == 0 else TABLE_ZEBRA_BG

        #============================================
        #===== First column | Result number =========
        #============================================

        tk.Label(
            table_frame,
            text=row,
            bg=row_bg,
            padx=10,
            pady=15
        ).grid(row=row, column=0, sticky="nsew")

        #============================================
        #===== Second column | Result content =======
        #============================================

        content = tk.Frame(table_frame, bg=row_bg)

        content.grid(
            row=row,
            column=1,
            sticky="nsew"
        )

        section = result.get("section") or {}

        document_title = section.get("showAs") or f"Document {index + 1}"

        tk.Label(
            content,
            text=document_title,
            font=(FONT, 11, "bold"),
            bg=row_bg,
            anchor="w",
            justify="left"
        ).pack(fill="x", padx=10, pady=(10, 3))

        document = result["document"]

        document_text = document[:DOCUMENT_MAX_LENGTH] + (
            "..." if len(document) > DOCUMENT_MAX_LENGTH else ""
        )

        tk.Label(
            content,
            text=document_text,
            font=(FONT, 10),
            fg=TABLE_FG,
            bg=row_bg,
            justify="left",
            anchor="w"
        ).pack(fill="x", padx=10, pady=(0, 10))

        #============================================
        #===== Debate section information ===========
        #============================================

        if section:

            section_type = section.get("debateType", "")

            tk.Label(
                content,
                text=f"Type: {section_type}",
                font=(FONT, 10),
                bg=row_bg,
                fg=TABLE_FG,
                anchor="w"
            ).pack(fill="x", padx=10, pady=(5, 5))

            #========================================
            #===== Voting information ===============
            #========================================

            for voting in section.get("votes") or []:

                # Voting subject
                tk.Label(
                    content,
                    text=voting.get("subject", ""),
                    font=(FONT, 10),
                    bg=row_bg,
                    fg=TABLE_FG,
                    justify="left",
                    anchor="w"
                ).pack(fill="x", padx=10, pady=(10, 5))

                # Votes count
                votes_no = voting.get("vote_count_no", 0)
                votes_yes = voting.get("vote_count_yes", 0)
                votes_abstain = voting.get("vote_count_abstain", 0)

                votes_frame = tk.Frame(content, bg=row_bg)
                votes_frame.pack(fill="x", padx=10, pady=(0, 5))

                # # Votes No
                # tk.Label(
                #     votes_frame,
                #     text=f"Votes No: {votes_no}",
                #     font=(FONT, 10, ),
                #     fg=MEMBERS_NO_BG,
                #     bg=row_bg
                # ).pack(side="left", padx=(0, 15))

                # # Votes Yes
                # tk.Label(
                #     votes_frame,
                #     text=f"Votes Yes: {votes_yes}",
                #     font=(FONT, 10),
                #     fg=MEMBERS_YES_BG,
                #     bg=row_bg
                # ).pack(side="left", padx=(0, 15))

                # # Votes Abstain
                # tk.Label(
                #     votes_frame,
                #     text=f"Votes Abstain: {votes_abstain}",
                #     font=(FONT, 10),
                #     fg=MEMBERS_ABS_BG,
                #     bg=row_bg
                # ).pack(side="left")

                #====================================
                #===== Group members by vote ========
                #====================================

                members = {
                        "Yes": [],
                        "No": [],
                        "Abstain": []
                    }

                for vote in voting.get("votes") or []:
                    member = vote.get("member") or {}
                    member_name = member.get("full_name") or vote.get("member_code")
                    vote_type = vote.get("vote")

                    if vote_type in members:
                        members[vote_type].append(member_name)

                #====================================
                #===== Display members ==============
                #====================================

                display_member_labels(
                    content,
                    f"Members voted Yes: {votes_yes}",
                    members["Yes"],
                    MEMBERS_YES_BG,
                    row_bg
                )

                display_member_labels(
                    content,
                    f"Members voted No: {votes_no}",
                    members["No"],
                    MEMBERS_NO_BG,
                    row_bg
                )

                display_member_labels(
                    content,
                    f"Members voted Abstain: {votes_abstain}",
                    members["Abstain"],
                    MEMBERS_ABS_BG,
                    row_bg
                )

                

        #============================================
        #===== Third column | % Similarity ==========
        #============================================

        similarity_fg = get_similarity_color(result["similarity"])

        tk.Label(
            table_frame,
            text=f"{result['similarity']:.0%}",
            font=(FONT, 12),
            fg=similarity_fg,
            bg=row_bg
        ).grid(row=row, column=2, sticky="nsew")

    table_frame.columnconfigure(1, weight=1)

def get_similarity_color(similarity):
    if similarity >= SIMILARITY_HIGH:
        return SIMILARITY_HIGH_FG
    elif similarity >= SIMILARITY_MED:
        return SIMILARITY_MED_FG
    elif similarity >= SIMILARITY_LOW:
        return SIMILARITY_LOW_FG
    else:
        return SIMILARITY_NONE

def search_click():
    hide_error()

    try:
        query = query_input.get().strip()
        results = enrich_results(query) # search(query)
        display_results(results)

    except QueryValidationError as err: #/*TODO: Control validation message and syst errors -> log*/
        show_error(err)
    except Exception as e:
        show_error("An unexpected error occurred. Please try again.")
        print(f"System error: {e}") 


def show_error(message):
    error_label.config(text=message)
    error_label.pack(
        after=search_frame,
        fill="x",
        anchor="w",
        pady=(5, 0),
        padx=(30, 0)
    )

def hide_error():
    error_label.pack_forget()




# ==============================================================
# =======  window ==============================================
# ==============================================================

window = tk.Tk()
window.title(TITLE)
window.geometry(WINDOW_SIZE)
window.configure(bg=BG)


# ==============================================================
# =======  header ==============================================
# ==============================================================
header_frame = tk.Frame(window, bg=TITLE_BG)
header_frame.pack(fill="x", padx=0, pady=0)

# Title and logo
title_frame = tk.Frame(header_frame, bg=TITLE_BG)
title_frame.pack(fill="x", padx=0, pady=0)

# logo = Image.open(LOGO_URL)
# logo = logo.resize((200, 80))
# photo = ImageTk.PhotoImage(logo)

# label_logo = tk.Label(title_frame, image=photo, bg=TITLE_BG)
# label_logo.image = photo
# label_logo.pack(side="left", padx=(20, 30), pady=5)

tk.Label(
    title_frame,
    text=TITLE,
    font=(FONT, 24),
    bg=TITLE_BG,
    fg=TITLE_FG
).pack(side="left")

# Description
tk.Label(
    header_frame,
    text=DESCRIPTION,
    font=(FONT, 16),
    bg=DESCRIPTION_BG,
    fg=DESCRIPTION_FG,
    pady=10
).pack(fill="x", padx=0, pady=(20, 0))

# ==============================================================
# =======  content =============================================
# ==============================================================
#search bar
content_frame = tk.Frame(window, bg=SEARCH_FRAME_BG)
content_frame.pack(fill="both", padx=30, pady=10, expand=True)

search_frame = tk.Frame(content_frame, bg=SEARCH_FRAME_BG)
search_frame.pack(fill="x", padx=30, pady=10)

# Search label
tk.Label(
    search_frame,
    text=SEARCH_PLACEHOLDER,
    font=(FONT, 14),
    fg=FG
).pack(anchor="w", pady=(0, 5))

# Search input
query_input = tk.Entry(
    search_frame,
    font=(FONT, 12)
)
query_input.pack(fill="x", ipady=8)
query_input.pack(
    side="left",
    fill="x",
    expand=True,
    ipady=8,
    padx=(0, 10)
)

search_button = tk.Button(
    search_frame,
    text="Search",
    command=search_click,
    bg=SEARCH_BUTTON_BG,
    fg=SEARCH_BUTTON_FG,
    font=(FONT, 12, "bold"),
    padx=25,
    pady=6,
    relief="flat",
    cursor="hand2"
)
search_button.pack(side="left")

# Error label
error_label = tk.Label(
    content_frame,
    text="",
    font=(FONT, 12),
    fg=SEARCH_ERROR,
    anchor="w"
)


#results table
results_count = tk.Label(
    content_frame,
    text="",
    bg=BG,
    fg=FG,
    font=(FONT, 11)
)
results_count.pack(anchor="w", padx=30, pady=10)

# table for results with scroll
table_container = tk.Frame(content_frame, bg=BG)
table_container.pack(fill="both", expand=True, padx=30, pady=10)
canvas = tk.Canvas(table_container, bg=BG, highlightthickness=0)

scrollbar = tk.Scrollbar(
    table_container,
    orient="vertical",
    command=canvas.yview
)
scrollbar.pack(side="right", fill="y")

canvas.pack(side="left", fill="both", expand=True)
canvas.config(yscrollcommand=scrollbar.set)

table_frame = tk.Frame(canvas, bg="#F4F2EA")
table_frame.pack(fill="both", expand=True)

table_window = canvas.create_window(
    (0, 0),
    window=table_frame,
    anchor="nw"
)

# update scroll area
table_frame.bind(
    "<Configure>",
    lambda event: canvas.config(scrollregion=canvas.bbox("all"))
)

# update table width
canvas.bind(
    "<Configure>",
    lambda event: canvas.itemconfig(table_window, width=event.width)
)
#add scroll event with mouse over table
canvas.bind_all(
    "<MouseWheel>",
    lambda event: canvas.yview_scroll(int(-event.delta / 120), "units")
)

# ==============================================================
# =======  footer ==============================================
# ==============================================================
footer_frame = tk.Frame(window, bg=TITLE_BG)
footer_frame.pack(side="bottom", fill="x", padx=0, pady=0)

tk.Label(
    footer_frame,
    text=FOOTER,
    font=(FONT, 12, "bold"),
    bg=TITLE_BG,
    fg=FOOTER_FG
).pack(pady=5)


# add window events

query_input.bind("<Return>", lambda event: search_click())

query_input.focus()

window.mainloop()


