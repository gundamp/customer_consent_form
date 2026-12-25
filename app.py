
# 1. Update SPREADSHEET_NAME and SHEET_NAME in this script
# 2. Update Google Sheets ID in Streamlit secrets on Streamlit cloud



import streamlit as st
import pandas as pd
from datetime import datetime, date
from zoneinfo import ZoneInfo
import re
import unicodedata

# Streamlit Cloud's servers run on UTC, so always use Sydney time
# (switches between AEDT +11 and AEST +10 automatically)
SYDNEY = ZoneInfo("Australia/Sydney")
import base64
import requests
import gspread
from google.oauth2.service_account import Credentials

#from streamlit_js_eval import streamlit_js_eval, get_geolocation

# Capture client IP & more
#info = streamlit_js_eval(js_expressions="window.navigator.userAgent", key="info")
#if info:
#    st.write("Client Info:", info)

#geo = get_geolocation()
#if geo:
#    st.write("IP-based Location:", geo)


# --- Google Sheets config ---------------------------------------------------
scope = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

# Load credentials from Streamlit secrets
creds = Credentials.from_service_account_info(
    dict(st.secrets["gcp_service_account"]),
    scopes=scope
)

def connect_to_gsheet(creds, spreadsheet_name, sheet_name):
    client = gspread.authorize(creds)
    spreadsheet = client.open(spreadsheet_name)
    return spreadsheet.worksheet(sheet_name)

# Set Google Sheet info
SPREADSHEET_NAME = 'Burwood'
SHEET_NAME = 'collate'
sheet_by_name = connect_to_gsheet(creds, SPREADSHEET_NAME, sheet_name = SHEET_NAME)
SHEET_NAME_backup = 'backup'
#sheet_by_name = connect_to_gsheet(creds, SPREADSHEET_NAME, sheet_name = SHEET_NAME)
sheet_backup = connect_to_gsheet(creds, SPREADSHEET_NAME, sheet_name = SHEET_NAME_backup)


# --- For image uploads -----------------------------------------------------
# Photos are sent to a Google Apps Script web app (apps_script.gs in this repo)
# that runs as YOUR Google account and saves them into your Drive folder.
# (Service accounts can't store files in a personal, non-Workspace Drive.)
# Streamlit secrets needed:
#   [photo_upload]
#   script_url = "https://script.google.com/macros/s/.../exec"
#   secret = "the same password you set as UPLOAD_SECRET in the script"
photo_upload = st.secrets["photo_upload"]

ALLOWED_IMG = ["png", "jpg", "jpeg", "heic"]

def safe_part(text):
    """Make text safe for a file name. Keeps letters in any language
    (e.g. José, 王小明); spaces and symbols become "-"."""
    text = unicodedata.normalize("NFC", str(text))
    return re.sub(r"[^\w-]+", "-", text).strip("-") or "unknown"

def upload_to_drive(uploaded_file, new_name):
    """Send a Streamlit UploadedFile to the Apps Script uploader. Returns a Drive view link."""
    payload = {
        "secret": photo_upload["secret"],
        "filename": new_name,
        "mimeType": uploaded_file.type or "application/octet-stream",
        "data": base64.b64encode(uploaded_file.getvalue()).decode("ascii"),
    }
    resp = requests.post(photo_upload["script_url"], json=payload, timeout=60)
    resp.raise_for_status()
    try:
        result = resp.json()
    except ValueError:
        raise RuntimeError("Uploader didn't return JSON - check the Apps Script deployment "
                           "('Execute as: Me', 'Who has access: Anyone').")
    if not result.get("ok"):
        raise RuntimeError(result.get("error", "Unknown upload error"))
    return result["url"]

def id_file_name(kind, uploaded_file):
    ext = uploaded_file.name.rsplit(".", 1)[-1].lower() if "." in uploaded_file.name else "jpg"
    stamp = datetime.now(SYDNEY).strftime("%Y%m%d-%H%M%S")
    return f"{stamp}_{safe_part(location)}_{safe_part(full_name)}_{kind}.{ext}"






# --- Page Config ------------------------------------------------------------
st.set_page_config(page_title="Tattoo & Piercing - Customer Consent & Release Form", page_icon="🖊️")
st.title("🖊️ Tattoo & Piercing - Customer Consent & Release Form")


st.markdown(
    f"<span style='color:blue'><strong>Please put in Date of Birth =]]</strong></span>",
    unsafe_allow_html=True
)

# --- DOB and Age Validation -------------------------------------------------
# dob = st.date_input(
#     "Date of Birth",
#     value=date(1990, 1, 1),
#     min_value=date(1900, 1, 1),
#     max_value=date.today(),
#     key="dob"
# )

today = datetime.now(SYDNEY).date()

dob_year = st.selectbox(
    "Birth Year",
    [""] + list(range(today.year, 1899, -1))
)

dob_month = st.selectbox(
    "Birth Month",
    [""] + list(range(1, 13)),
    format_func=lambda m: "" if m == "" else date(2000, m, 1).strftime("%B")
)

dob_day = st.selectbox(
    "Birth Day",
    [""] + list(range(1, 32))
)

location = st.selectbox(
    "Shop Location",
    ["", "Burwood", "Chatswood", "Parramatta"],
    key="location"
)


dob = None
age = None
dob_error = False

if dob_year and dob_month and dob_day:
    try:
        dob = date(int(dob_year), int(dob_month), int(dob_day))
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

        st.markdown(
            f"<span style='color:blue'><strong>The Date of Birth you've put in is {dob.strftime('%B %d, %Y')}</strong></span>",
            unsafe_allow_html=True
        )
        st.markdown(f"**Age (last birthday):** {age}")

    except ValueError:
        dob_error = True
        st.error("Please select a valid Date of Birth.")

service = st.selectbox("Select a Service", ["Tattoo", "Piercing"], key = "service")

### Free-text
if service == "Tattoo":
    #artist = st.selectbox("Artist", ["Raku", "Kobey", "Violet", "Emily", "Jusqu", "Bonnie", "Phoebe"], key = "artist")
    artist = st.text_input("Artist")
else:
    #artist = "Piercing"
    artist = st.text_input("Artist")

# Calculate Age
# today = date.today()
# age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
# st.markdown(f"**Age (last birthday):** {age}")

underage_tattoo = dob is not None and service == "Tattoo" and age < 18
underage_other = dob is not None and service != "Tattoo" and age < 16

guardian_name = ""
guardian_id_type = "Other"
guardian_id_no = ""

if underage_tattoo:
    st.warning("⚠️ You must be at least 18 years old for this service.")
elif underage_other:
    st.warning("⚠️ Your guardian must fill out the following information for this service.")

    # Show guardian information fields
    st.markdown("### Guardian Information (Required for Underage Consent)")
    guardian_name = st.text_input("Guardian's Full Name")
    #guardian_relationship = st.text_input("Relationship to Minor")
    guardian_id_type = st.selectbox("Guardian's ID Type", ["Driver's License", "Passport", "Photo ID", "Other"])
    #guardian_id_no = st.text_input("Guardian's ID Number")   # removed: guardian ID photo is uploaded instead
    # (Guardian ID photo upload is inside the main form below)

# --- Consent Text -----------------------------------------------------------
st.markdown("""
I hereby give consent to the Artist named in this form of the Tattoo & Piercing studio to perform a tattoo and in consideration of doing so, I hereby release the tattoo studio, and its employees and agents from all manner of liabilities, claims, actions and demands in law or in equity, which I or my heirs might now or hereafter have by reason of complying with my request to be tattooed.

I fully understand that any employee or agent of this Tattoo & Piercing Studio when performing a tattoo does not act in the capacity of a medical professional. The suggestions made by any employee or agent of this studio are just suggestions. They are not to be construed as, or substituted for, advice from a medical professional.

I UNDERSTAND THAT I WILL BE TATTOOED USING appropriate techniques, instruments and pigments. To ensure proper healing of my tattoo, I agree to follow the written and verbal Tattoo Aftercare instructions that will be provided until healing is complete. I understand that a tattoo may take two weeks or more to heal.

I WILLINGLY SUBMIT TO THESE PROCEDURES with a full understanding of possible complications such as but not limited to infection, allergic reason or rejection of the ink.
            Neither the Artist named in this form nor this Tattoo & Piercing studio is responsible for the meaning or spelling of the symbol that I have provided to them or chosen from the flash design sheets.           

I HAVE RECEIVED A COPY OF THE WRITTEN TATTOO AFTERCARE INSTRUCTIONS which I have read and fully understood and hereby assume full responsibility for aftercare and cleanliness. I understand that by having this tattoo performed that I am making a permanent change to my body and no claims have been made regarding the ability to undo the changes made.            

""")

# --- Form Section -----------------------------------------------------------
with st.form("consent_form", clear_on_submit = False):
    full_name = st.text_input("Full Name")
    email = st.text_input("Email Address")

    email_pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"

    if email and not re.fullmatch(email_pattern, email):
        st.error("Please enter a valid email address.")

    postcode = st.text_input("Postcode")
    phone = st.text_input("Phone Number")

# Validate the phone number
    if phone and not re.fullmatch(r"0\d{9}", phone):
        st.error("Phone number must be exactly 10 digits and start with 0.")

    #id_type = st.selectbox("ID Type", ["Driver's License", "Passport", "Photo ID", "Other"])   # removed: ID photo is uploaded instead
    #id_number = st.text_input("ID Number")   # removed: ID photo is uploaded instead
    #id_expiry_date = st.date_input("ID Expiry Date", datetime.today(), min_value = date.today(), max_value=date(2049,12,31))

    # On phones/tablets this also offers "Take Photo" from the camera
    # Under-16 piercings: only the guardian's ID photo is asked for.
    # Everyone else: only the customer's own ID photo.
    id_photo = None
    guardian_id_photo = None
    if not underage_other:
        id_photo = st.file_uploader("Upload a photo of your ID", type = ALLOWED_IMG, key = "id_photo")
    else:
        guardian_id_photo = st.file_uploader("Upload a photo of Guardian's ID", type = ALLOWED_IMG, key = "guardian_id_photo")
    #artist = st.selectbox("Artist", ["Artist 1", "Artist 2", "Artist 3"])
    #placement = st.text_input("Placement (i.e. where)")
    #description = st.text_input("Description (P for Piercing)")
    deposit = st.number_input("Deposit ($0 if not applicable)", min_value = 0, format = "%d", step = 1)
    ### Allow $0
    price = st.number_input("Total Price", min_value = 0, format = "%d", step = 1)

    pay_method = st.selectbox("Payment Method", ["Cash", "Card", "Payment Not Required"])

    source = st.selectbox("How did you hear about us =]", ["Instagram", "Google", "Red Note", "Website", "Friends / Word of Mouth", "Other"], key = "source")

    st.markdown("""
    <u><strong>PLEASE ANSWER THE FOLLOWING QUESTIONS</strong></u><br>
    <i>ANSWERING "YES" TO ANY OF THESE QUESTIONS DOES NOT NECESSARILY PRECLUDE THE PERSON FROM RECEIVING A TATTOO:</i>
                
                """, unsafe_allow_html=True)

    q_eat = st.radio("Have you eaten within the last four (4) hours?", ["Yes", "No"])
    q_alcohol = st.radio("Have you had any alcoholic beverages in the last eight (8) hours?", ["Yes", "No"], index = 1)
    q_med = st.radio("Have you taken aspirin, ibuprofen or blood thinners in the last twenty four (24) hours?", ["Yes", "No"], index = 1)
    q_bleed = st.radio("Are you prone to heavy bleeding?", ["Yes", "No"], index = 1)
    q_faint = st.radio("Are you prone to fainting?", ["Yes", "No"], index = 1)
    q_breastfeed = st.radio("Are you pregnant or breastfeeding?", ["Yes", "No"], index = 1)
    q_bloodpressure = st.radio("Do you have high blood pressure?", ["Yes", "No"], index = 1)
    q_latex = st.radio("Do you have a latex allergy?", ["Yes", "No"], index = 1)
    q_allergy = st.radio("Do you have any other known allergies?", ["Yes", "No"], index = 1)
    allergy_details = st.text_input("If yes, please advise:", key="allergy_details") if q_allergy == "Yes" else ""

    q_other = st.radio("Do you have any other conditions which might affect the healing of this tattoo?", ["Yes", "No"], index = 1)
    other_details = st.text_input("If yes, please advise:", key="other_details") if q_other == "Yes" else ""

    st.markdown("""
                I acknowledge that the sterilisation method used was explained to my full satisfaction. I had the opportunity to ask questions
                regarding this procedure. All questions were answered to my satisfaction. All equipments during the procedure was opened in front of me.
                I witnessed the disposal of the tattoo needle(s) into regulated sharps container. Both written and verbal Tattoo Aftercare Instructions
                were provided to me. I have read this Tattoo and Piercing Consent and Release Form and confirm that all the information I have given is correct.
                I understand that this is a release form and I agree to be legally bound by it.

            
                
                """)

    date_of_consent = st.date_input("Date of Consent", today)
    #signature = st.text_area("Signature (please print your name)")
    signature = ""

    disabled = underage_tattoo #or underage_other
    submitted = st.form_submit_button("Submit", disabled = disabled)


# --- Submission Handling -----------------------------------------------------
phone_valid = re.fullmatch(r"0\d{9}", phone)
email_valid = re.fullmatch(r"^[\w\.-]+@[\w\.-]+\.\w+$", email)

if submitted:

    if dob is None:
        st.error("❌ Please select your full Date of Birth.")

    elif dob_error:
        st.error("❌ Please select a valid Date of Birth.")
        
    elif not location or not full_name or not email or not phone or not artist or not pay_method:
        st.error("❌ Please complete all required fields.")

    elif not phone_valid:
        st.error("❌ Phone number must be exactly 10 digits and start with 0.")
    
    elif not email_valid:
        st.error("❌ Please enter a valid email address.")

    elif price is None:
            st.error("Please enter the price.")

    elif underage_other and (not guardian_name or not guardian_id_type):
        st.error("❌ Please fill out Guardian information.")

    elif not underage_other and id_photo is None:
        st.error("❌ Please upload a photo of your ID.")

    elif underage_other and guardian_id_photo is None:
        st.error("❌ Please upload a photo of Guardian's ID.")

    else:
        # ID photos are required. Upload them first; if an upload fails,
        # nothing is saved to the sheet and the customer can press Submit again.
        id_photo_link = ""
        guardian_photo_link = ""
        for kind, photo in [("ID", id_photo), ("guardian-ID", guardian_id_photo)]:
            if photo is None:
                continue
            try:
                with st.spinner(f"Uploading {kind} photo..."):
                    link = upload_to_drive(photo, id_file_name(kind, photo))
                if kind == "ID":
                    id_photo_link = link
                else:
                    guardian_photo_link = link
            except Exception as e:
                st.error(f"❌ The {kind} photo couldn't be uploaded, so your form has not been saved yet. Please press Submit again, or ask staff for help.")
                st.caption(f"Details: {e}")
                st.stop()

        row = [
            date_of_consent.isoformat(),
            location,
            artist,
            service,
            deposit,
            price,
            pay_method,
            '',
            '',
            postcode,
            source,
            full_name,
            dob.isoformat(),
            age,
            phone,
            email,
            '',   # ID type (removed from form; kept blank so columns line up)
            '',   # ID number (removed from form; kept blank so columns line up)
            #id_expiry_date.isoformat(),
            '',
            q_eat,
            q_alcohol,
            q_med,
            q_bleed,
            q_faint,
            q_breastfeed,
            q_bloodpressure,
            q_latex,
            q_allergy,
            allergy_details,
            q_other,
            other_details,
            signature,
            guardian_name,
            guardian_id_type,
            guardian_id_no,
            id_photo_link,          # new column: link to customer ID photo
            guardian_photo_link     # new column: link to guardian ID photo
        ]

       

# Compute the next empty row index
        next_row = len(sheet_by_name.get_all_values()) + 1
        cell_range = f"A{next_row}"
        sheet_by_name.update(cell_range, [row])

        next_row_backup = len(sheet_backup.get_all_values()) + 1
        cell_range_backup = f"A{next_row_backup}"
        sheet_backup.update(cell_range_backup, [row])

    #sheet_by_name.append_row(row)
        st.success("✅ Thank you! Your response has been recorded.")

# --- Footer ------------------------------------------------------------------
st.markdown("---")
# st.caption("Built with ❤️ using Streamlit")
