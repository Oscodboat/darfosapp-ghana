import streamlit as st
import pandas as pd
import collections, io, hashlib, time, re, zipfile, tarfile, json, random
import plotly.express as px
from datetime import date, timedelta, datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from supabase import create_client

st.set_page_config(page_title="DARFOSAPP", page_icon="🔍", layout="wide")
if "privacy" in st.query_params:
    st.title("DARFOSAPP Privacy Policy")
    st.write("DARFOSAPP is a fraud, digital and mobile forensic investigation app. We collect username, account expiry, payment confirmation and investigation files/records entered or uploaded by the user to operate fraud tests, digital/mobile forensic analysis and reports. Uploaded evidence is processed for the investigator's case. We do not sell personal data. Passwords are stored hashed. Users must only upload data/devices they own or have consent, employer authority or court order for, under Ghana Data Protection Act 843 and Cybersecurity Act 1038. Contact DARFOS on WhatsApp +233246963816 to correct or delete account data.")
    st.stop()
PRICE=300
MOMO_NUMBER="024 696 3816"
WA_NUMBER="+233246963816"
ADMIN_USERNAME=st.secrets.get("ADMIN_USERNAME","admin")
ADMIN_PASSWORD=st.secrets.get("ADMIN_PASSWORD","change-me-local-only")
supabase=create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
RETRIEVER_CODE=r'''
import subprocess
import zipfile
import hashlib
import os
from datetime import datetime

ADB = r"C:\Users\user\Desktop\platform-tools\adb.exe"
print("DARFOS Mobile Retriever")
print("Only extract phone you own or have consent / court order for.")
print("Phone must be ON, unlocked, USB debugging allowed.")
input("Press Enter when phone is connected and unlocked...")

def adb_shell(command):
    result = subprocess.run([ADB, "shell", command], capture_output=True)
    stdout = result.stdout.decode("utf-8", errors="ignore") if result.stdout else ""
    stderr = result.stderr.decode("utf-8", errors="ignore") if result.stderr else ""
    return stdout + stderr

devices_result = subprocess.run([ADB, "devices"], capture_output=True)
print(devices_result.stdout.decode("utf-8", errors="ignore"))

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
folder = f"DARFOS_Evidence_{timestamp}"
os.makedirs(folder, exist_ok=True)

commands = {
    "01_device_info.txt": "getprop",
    "02_contacts.txt": "content query --uri content://com.android.contacts/data --projection display_name:data1",
    "03_sms.txt": "content query --uri content://sms --projection address:body:date:type",
    "04_calls.txt": "content query --uri content://call_log/calls --projection number:name:date:duration:type",
    "05_packages.txt": "pm list packages",
    "06_files_download.txt": "ls -la /sdcard/Download",
    "07_files_dcmi.txt": "ls -laR /sdcard/DCIM",
    "08_deleted_trash.txt": "ls -laR /sdcard/.Trash /sdcard/Android/data/com.google.android.apps.photos 2>/dev/null",
    "09_thumbnails.txt": "ls -laR /sdcard/DCIM/.thumbnails 2>/dev/null",
    "10_wa_media.txt": "ls -laR /sdcard/Android/media/com.whatsapp 2>/dev/null",
    "11_wa_databases.txt": "ls -la /sdcard/Android/media/com.whatsapp/WhatsApp/Databases /sdcard/WhatsApp/Databases 2>/dev/null",
    "12_battery.txt": "dumpsys battery",
    "13_location.txt": "dumpsys location",
    "14_wifi.txt": "dumpsys wifi",
    "15_accounts.txt": "dumpsys account",
    "16_storage.txt": "df -h",
}

for filename, command in commands.items():
    print("Extracting", filename)
    output = adb_shell(command)
    with open(os.path.join(folder, filename), "w", encoding="utf-8", errors="ignore") as f:
        f.write(output)

zip_name = folder + ".zip"
with zipfile.ZipFile(zip_name, "w", zipfile.ZIP_DEFLATED) as zf:
    for filename in os.listdir(folder):
        zf.write(os.path.join(folder, filename), filename)

data = open(zip_name, "rb").read()
print("Created:", zip_name)
print("Size:", len(data), "bytes")
print("SHA-256:", hashlib.sha256(data).hexdigest())
print("MD5:", hashlib.md5(data).hexdigest())
print("Upload this zip to DARFOSAPP Mobile Image Analyzer and Digital Forensic Imaging.")
input("Press Enter to close...")

'''
def hash_pw(pw):
    return hashlib.sha256(("darfosapp-salt-"+pw).encode()).hexdigest()
def get_user(username):
    res=supabase.table("users").select("*").eq("username",username).execute()
    return res.data[0] if res.data else None
def save_record(prefix,parts):
    rid=prefix+str(int(time.time()*1000))
    data="|".join([str(x).replace("|","/") for x in parts])
    supabase.table("users").insert({"username":rid,"password":hash_pw(rid),"expiry":"2099-12-31","plan":prefix.strip("_")+"|"+data}).execute()
def get_records(prefix):
    rows=supabase.table("users").select("*").execute().data or []
    out=[]
    for u in rows:
        if str(u.get("username","")).startswith(prefix):
            out.append(str(u.get("plan","")).split("|")[1:])
    return out
if "user" not in st.session_state: st.session_state.user=None
if "login_attempts" not in st.session_state: st.session_state.login_attempts=0
if "lock_until" not in st.session_state: st.session_state.lock_until=0
if "captcha_a" not in st.session_state: st.session_state.captcha_a=random.randint(2,9)
if "captcha_b" not in st.session_state: st.session_state.captcha_b=random.randint(2,9)
if "cases" not in st.session_state: st.session_state.cases=[]
if st.session_state.user is None:
    st.title("🔍 DARFOSAPP")
    st.subheader("Fraud, Digital & Mobile Forensic Investigation App")
    st.write("Act 843, Act 1038, NRCD 323, ISO/IEC 27037, NIST SP 800-86")
    st.write(f"Pro: GHc {PRICE}/month | Free Trial: 3 days")
    tab1,tab2,tab3=st.tabs(["Login","Register Free Trial","Forgot Password"])
    with tab1:
        username=st.text_input("Username",key="login_user")
        password=st.text_input("Password",type="password",key="login_pw")
        st.caption("🔐 Login Security: answer security question. 5 wrong attempts locks login for 5 minutes.")
        captcha=st.number_input(f"Security Question: What is {st.session_state.captcha_a} + {st.session_state.captcha_b} ?",min_value=0,max_value=99,step=1,key="login_captcha")
        if st.button("Login"):
            if time.time()<st.session_state.lock_until: st.error("Locked. Wait 5 minutes.")
            elif int(captcha)!=st.session_state.captcha_a+st.session_state.captcha_b:
                st.session_state.captcha_a=random.randint(2,9); st.session_state.captcha_b=random.randint(2,9); st.error("Wrong security answer.")
            elif username==ADMIN_USERNAME and (password==ADMIN_PASSWORD or (get_user(username) and get_user(username)["password"]==hash_pw(password))):
                st.session_state.user="admin"; st.rerun()
            else:
                user=get_user(username)
                if user and user["password"]==hash_pw(password):
                    st.session_state.user=username; st.rerun()
                else:
                    st.session_state.login_attempts+=1
                    if st.session_state.login_attempts>=5:
                        st.session_state.lock_until=time.time()+300; st.session_state.login_attempts=0
                        st.error("Too many wrong attempts. Locked 5 minutes.")
                    else: st.error("Wrong username or password.")
    with tab2:
        st.header("Register - Investigators Only"); st.warning("Only investigators. All fields mandatory. Fill all, then click Create Account.")
        with st.form("register_form"):
            full_name=st.text_input("Full Name *"); new_user=st.text_input("Choose Username *"); new_pw=st.text_input("Choose Password *",type="password")
            phone=st.text_input("Phone Number (WhatsApp) *",key="reg_phone2"); email=st.text_input("Email Address *",key="reg_email2")
            occupation=st.selectbox("Occupation / Profession *",["","Forensic Accountant","Fraud Investigator","Auditor","Accountant","Police Investigator","Digital Forensic Investigator","Mobile Forensic Investigator","Compliance Officer","Risk Officer","Internal Auditor","Tax Investigator","Bank Investigator","Insurance Investigator","Lecturer / Student - Forensic Accounting","Other Investigator"])
            organization=st.text_input("Organization / Institution *",key="reg_org2"); location=st.text_input("Location / City *",key="reg_location2"); id_number=st.text_input("Staff ID / Professional ID / Student ID *",key="reg_id2")
            investigator_decl=st.checkbox("I declare I am an investigator / forensic, audit, compliance or law enforcement professional *")
            agree=st.checkbox("I agree to lawful use under Ghana law, only devices/data I own or have consent/court order for *")
            submitted=st.form_submit_button("Create Account - 3 Days Free")
        if submitted:
            email=st.session_state.get("reg_email2",email); location=st.session_state.get("reg_location2",location)
            missing=[n for n,v in [("Full Name",full_name),("Username",new_user),("Password",new_pw),("Phone",phone),("Email",email),("Occupation",occupation),("Organization",organization),("Location",location),("ID Number",id_number)] if not str(v).strip()]
            if missing: st.error("All registration fields are mandatory. Missing: "+", ".join(missing))
            elif "@" not in email: st.error("Enter correct email.")
            elif len(re.sub(r"\D","",phone))<10: st.error("Enter correct phone.")
            elif not investigator_decl: st.error("Only investigators. Tick declaration.")
            elif not agree: st.error("Tick lawful use agreement.")
            elif len(new_pw)<6: st.error("Password at least 6 characters.")
            elif get_user(new_user) or new_user==ADMIN_USERNAME: st.error("Username exists.")
            else:
                expiry=str(date.today()+timedelta(days=3)); details="|".join([full_name,phone,email,occupation,organization,location,id_number])
                try:
                    supabase.table("users").insert({"username":new_user,"password":hash_pw(new_pw),"expiry":expiry,"plan":"Trial","full_name":full_name,"phone":phone,"email":email,"occupation":occupation,"organization":organization,"location":location,"id_number":id_number}).execute(); st.success(f"Created. Trial expires {expiry}. Login.")
                except Exception:
                    try: supabase.table("users").insert({"username":new_user,"password":hash_pw(new_pw),"expiry":expiry,"plan":"Trial|"+details}).execute(); st.success(f"Created. Trial expires {expiry}. Login.")
                    except Exception as e: st.error(f"Registration failed: {e}")
    with tab3:
        st.header("Forgot Password / Password Recovery")
        fp_user=st.text_input("Your Username",key="fp_user")
        st.write("For security, password reset is done by admin after identity/payment verification. Do not share OTP or old password.")
        st.link_button("Request Password Reset on WhatsApp","https://wa.me/233246963816?text=I%20forgot%20my%20DARFOSAPP%20password.%20My%20username%20is%20"+fp_user)
        st.info("Admin will verify you and set a temporary password. Login and change it immediately if admin gives you one.")
    st.write(f"Pay Pro GHc {PRICE} MoMo {MOMO_NUMBER} DARKWAH BOATENG WA {WA_NUMBER}")
    st.stop()
current_user=st.session_state.user
is_admin=current_user=="admin"
is_active=True; expiry_date=None; plan="Admin"
if not is_admin:
    user=get_user(current_user); expiry_date=date.fromisoformat(user["expiry"]); plan=str(user["plan"]).split("|")[0]; is_active=date.today()<=expiry_date
st.sidebar.title("🔍 DARFOSAPP"); st.sidebar.write(f"Welcome, {current_user}")
if not is_admin:
    st.sidebar.write(f"Plan: {plan}"); st.sidebar.write(f"Expiry: {expiry_date}")
    if is_active:
        days_left=(expiry_date-date.today()).days; st.sidebar.success(f"Account Active - {days_left} days left")
        if days_left<=3: st.sidebar.warning(f"⚠️ Expiry Reminder: {days_left} days left. Pay GHc {PRICE} MoMo {MOMO_NUMBER} to renew.")
    else:
        st.sidebar.error("Expired - Please Pay")
menu=["Dashboard","Risk Score","Benford's Law Test","Duplicate Test","Round & Threshold","Weekend & Night","Split Payment","Same Amount","Supplier Concentration","Missing Sequence","High Value & Outlier","Negative & Reversal","New & Dormant Supplier","Payroll Fraud","Procurement Fraud","Journal Fraud","Ghana Tax & MoMo","Extract From Device","Digital Forensics","Digital Forensic Imaging","Mobile Forensics","Mobile Image Analyzer","Compliance & Ghana Law","Case Management","Download Report","Pay / Renew","Feedback","My Profile","Payment Proof","My Cases","Auto Fraud Summary","Change Password"]
if is_admin: menu.append("Admin Panel")
page=st.sidebar.radio("Menu",menu)
if st.session_state.get("last_audit_page")!=page:
    st.session_state.last_audit_page=page
    try: save_record("__audit__",[current_user,page,str(date.today())])
    except Exception: pass
if st.sidebar.button("Logout"): st.session_state.user=None; st.rerun()
st.sidebar.caption("DARFOSAPP Version 7.29 Fixed Retriever Edition")
st.sidebar.caption("Developed by DARKWAH BOATENG - Fraud Investigator (GAFM), CITLFA-Ghana (Graduant), MSc Financial Engineering Student (WQU), MSc Forensic Accounting/Investigator Student (GCTU), PgD Security Management and Intelligence Studies")
try:
    broadcasts=get_records("__broadcast__")
    if broadcasts: st.info("📢 Admin Announcement: "+broadcasts[-1][1]+" ("+broadcasts[-1][0]+")")
except Exception: pass
if page=="Auto Fraud Summary":
    st.title("📊 Auto Fraud Summary"); st.write("Upload Excel/CSV with supplier, amount, date. App calculates fraud summary automatically.")
    auto_file=st.file_uploader("Upload Excel or CSV",type=["csv","xlsx","xls"],key="auto_file")
    if auto_file:
        adf=pd.read_csv(auto_file) if auto_file.name.endswith(".csv") else pd.read_excel(auto_file)
        adf.columns=[str(c).strip().lower() for c in adf.columns]
        if "amount" in adf:
            adf["amount"]=pd.to_numeric(adf["amount"],errors="coerce").fillna(0)
            dup=adf[adf.duplicated(subset=[c for c in ["supplier","amount","date"] if c in adf],keep=False)] if "supplier" in adf else adf[adf.duplicated(subset=["amount"],keep=False)]
            rnd=adf[(adf.amount%1000==0)&(adf.amount>0)]; highv=adf[adf.amount>=adf.amount.quantile(0.95)] if len(adf)>3 else adf
            c1,c2,c3,c4=st.columns(4); c1.metric("Transactions",len(adf)); c2.metric("Total GHc",f"{adf.amount.sum():,.2f}"); c3.metric("Duplicates",len(dup)); c4.metric("Round Amounts",len(rnd))
            st.metric("High Value / Outlier",len(highv)); st.header("Duplicates"); st.dataframe(dup,use_container_width=True); st.header("Round Amounts"); st.dataframe(rnd,use_container_width=True); st.header("High Value"); st.dataframe(highv,use_container_width=True)
            st.header("Benford's Law Chart")
            first_digit=adf[adf.amount>0].amount.astype(str).str.extract(r"([1-9])")[0].astype(int)
            benford=first_digit.value_counts(normalize=True).reindex(range(1,10),fill_value=0)*100
            expected=pd.Series({d:100*__import__("math").log10(1+1/d) for d in range(1,10)})
            bdf=pd.DataFrame({"Actual %":benford,"Benford Expected %":expected}); st.bar_chart(bdf); st.dataframe(bdf,use_container_width=True)
            risk_score=min(100,int(len(dup)*5+len(rnd)*3+len(highv)*2)); st.metric("Fraud Risk Score",f"{risk_score}/100"); st.progress(risk_score/100)
            if "supplier" in adf:
                st.header("Supplier Risk Ranking")
                sup=adf.groupby("supplier").agg(transactions=("amount","count"),total=("amount","sum"),average=("amount","mean")).reset_index().sort_values("total",ascending=False)
                st.dataframe(sup,use_container_width=True); st.bar_chart(sup.set_index("supplier")["total"].head(10))
            for staff_col in ["entered_by","staff","staff_name","user","created_by","officer"]:
                if staff_col in adf:
                    st.header("Staff Risk Ranking - "+staff_col)
                    staff=adf.groupby(staff_col).agg(transactions=("amount","count"),total=("amount","sum"),average=("amount","mean")).reset_index().sort_values("total",ascending=False)
                    st.dataframe(staff,use_container_width=True); break
            for col in ["bank_account","momo_number","phone","account_number"]:
                if col in adf:
                    st.header("Duplicate "+col)
                    st.dataframe(adf[adf.duplicated(subset=[col],keep=False)].sort_values(col),use_container_width=True)
            for col in ["invoice_no","invoice_number","cheque_no","receipt_no","document_no"]:
                if col in adf:
                    nums=pd.to_numeric(adf[col].astype(str).str.extract(r"(\d+)")[0],errors="coerce").dropna().astype(int)
                    if len(nums):
                        missing=[n for n in range(nums.min(),nums.max()+1) if n not in set(nums)]
                        st.header("Missing Sequence - "+col); st.write(f"Missing numbers: {missing[:100]}"); st.metric("Missing Count",len(missing))
                    break
            if "date" in adf:
                adf["date_parsed"]=pd.to_datetime(adf["date"],errors="coerce")
                weekend_df=adf[adf.date_parsed.dt.dayofweek>=5]; st.header("Weekend Payments"); st.metric("Weekend Count",len(weekend_df)); st.dataframe(weekend_df,use_container_width=True)
            threshold=st.number_input("Approval Threshold GHc",min_value=0.0,value=5000.0,step=500.0,key="auto_threshold")
            split_df=adf[(adf.amount<threshold)&(adf.amount>=threshold*0.8)]; st.header("Split / Just Below Threshold"); st.metric("Just Below Threshold Count",len(split_df)); st.dataframe(split_df,use_container_width=True)
            same_amt=adf[adf.duplicated(subset=["amount"],keep=False)].sort_values("amount"); st.header("Same Amount Payments"); st.dataframe(same_amt,use_container_width=True)
            neg=adf[adf.amount<0]; st.header("Negative / Reversal"); st.dataframe(neg,use_container_width=True)
            if "supplier" in adf and "date" in adf:
                dormant=adf.groupby("supplier")["date_parsed"].agg(["min","max","count"]).reset_index(); st.header("New Supplier / First Payment Date"); st.dataframe(dormant.sort_values("min",ascending=False),use_container_width=True)
            st.download_button("Download Auto Summary CSV",adf.to_csv(index=False).encode(),"auto_fraud_summary.csv","text/csv")
        else: st.error("File must have amount column.")
    st.stop()
if page=="My Profile":
    st.title("👤 My Profile")
    if is_admin: st.info("Admin profile is managed in Streamlit Secrets.")
    else:
        u=get_user(current_user); parts=str(u.get("plan","")).split("|"); details=(parts[1:8]+[""]*7)[:7] if len(parts)>=8 else [u.get("full_name",""),u.get("phone",""),u.get("email",""),u.get("occupation",""),u.get("organization",""),u.get("location",""),u.get("id_number","")]
        with st.form("profile_form"):
            pf_name=st.text_input("Full Name *",value=details[0] or ""); pf_phone=st.text_input("Phone *",value=details[1] or ""); pf_email=st.text_input("Email *",value=details[2] or ""); pf_occ=st.text_input("Occupation / Profession *",value=details[3] or ""); pf_org=st.text_input("Organization *",value=details[4] or ""); pf_loc=st.text_input("Location *",value=details[5] or ""); pf_id=st.text_input("ID Number *",value=details[6] or "")
            pf_submit=st.form_submit_button("Save Profile")
        if pf_submit:
            if not all([pf_name.strip(),pf_phone.strip(),pf_email.strip(),pf_occ.strip(),pf_org.strip(),pf_loc.strip(),pf_id.strip()]): st.error("All profile fields mandatory.")
            else:
                plan_type=parts[0] if parts else "Trial"; new_plan=plan_type+"|"+"|".join([pf_name,pf_phone,pf_email,pf_occ,pf_org,pf_loc,pf_id])
                supabase.table("users").update({"plan":new_plan}).eq("username",current_user).execute(); st.success("Profile saved. Admin can see updated contact.")
    st.stop()
if page=="Payment Proof":
    st.title("🧾 Payment Proof"); st.write(f"Pay GHc {PRICE} MoMo {MOMO_NUMBER} DARKWAH BOATENG, then submit proof here and send screenshot on WhatsApp {WA_NUMBER}.")
    pay_amount=st.number_input("Amount Paid GHc",min_value=0.0,step=1.0); pay_txn=st.text_input("MoMo Transaction ID *"); pay_phone=st.text_input("Phone Used for Payment *"); proof=st.file_uploader("Upload Payment Screenshot",type=["png","jpg","jpeg"])
    if st.button("Submit Payment Proof"):
        if not pay_txn.strip() or not pay_phone.strip() or pay_amount<=0: st.error("Amount, Transaction ID and phone mandatory.")
        else:
            proof_name=proof.name if proof else "No screenshot"; proof_hash=hashlib.sha256(proof.getvalue()).hexdigest() if proof else ""
            try: save_record("__payment__",[current_user,pay_amount,pay_txn,pay_phone,proof_name,proof_hash,str(date.today())]); st.success("Payment proof sent to admin. Send screenshot on WhatsApp too.")
            except Exception as e: st.error(f"Payment proof failed: {e}")
    st.stop()
if page=="My Cases":
    st.title("🗂️ My Cases")
    with st.form("case_form"):
        case_title=st.text_input("Case Title *"); case_suspect=st.text_input("Suspect / Subject *"); case_status=st.selectbox("Status",["Open","Under Investigation","Evidence Review","Reported","Closed"]); case_notes=st.text_area("Case Notes *")
        case_submit=st.form_submit_button("Save Case")
    if case_submit:
        if not all([case_title.strip(),case_suspect.strip(),case_notes.strip()]): st.error("Case title, suspect and notes mandatory.")
        else:
            try: save_record("__case__",[current_user,case_title,case_suspect,case_status,case_notes,str(date.today())]); st.success("Case saved.")
            except Exception as e: st.error(f"Case failed: {e}")
    try:
        cases=[c for c in get_records("__case__") if c and (is_admin or c[0]==current_user)]
        if cases: st.dataframe(pd.DataFrame(cases,columns=["username","case_title","suspect","status","notes","date"][:len(cases[0])]),use_container_width=True)
        else: st.info("No saved cases yet.")
    except Exception: st.info("No saved cases yet.")
    st.stop()
if page=="Feedback":
    st.title("💬 User Feedback"); fb_category=st.selectbox("Feedback Category",["General","Bug / Error","Feature Request","Payment","Fraud Test","Mobile Forensics","Digital Forensics","Report","Other"]); fb_rating=st.slider("Rating",1,5,5); fb_message=st.text_area("Your Feedback *"); fb_phone=st.text_input("Phone Number for Follow-up *")
    if st.button("Send Feedback"):
        if not fb_message.strip() or not fb_phone.strip(): st.error("Feedback and phone mandatory.")
        else:
            try: supabase.table("feedback").insert({"username":current_user,"category":fb_category,"rating":fb_rating,"message":fb_message,"phone":fb_phone}).execute(); st.success("Feedback sent to admin.")
            except Exception:
                try:
                    fb_id="__feedback__"+str(int(time.time()))
                    fb_data="|".join([current_user,fb_category,str(fb_rating),fb_phone,fb_message.replace("|","/")])
                    supabase.table("users").insert({"username":fb_id,"password":hash_pw(fb_id),"expiry":"2099-12-31","plan":"Feedback|"+fb_data}).execute(); st.success("Feedback sent to admin.")
                except Exception as e: st.error(f"Feedback failed: {e}")
    st.stop()
if page=="Change Password":
    st.title("🔐 Change Password"); old_pw=st.text_input("Current Password",type="password"); new_pw2=st.text_input("New Password",type="password"); confirm_pw=st.text_input("Confirm New Password",type="password")
    if st.button("Change Password"):
        if len(new_pw2)<6: st.error("New password at least 6 characters.")
        elif new_pw2!=confirm_pw: st.error("Passwords do not match.")
        elif is_admin:
            admin_row=get_user(ADMIN_USERNAME)
            if old_pw!=ADMIN_PASSWORD and not (admin_row and admin_row["password"]==hash_pw(old_pw)): st.error("Current admin password wrong.")
            elif admin_row: supabase.table("users").update({"password":hash_pw(new_pw2)}).eq("username",ADMIN_USERNAME).execute(); st.success("Admin password changed.")
            else: supabase.table("users").insert({"username":ADMIN_USERNAME,"password":hash_pw(new_pw2),"expiry":"2099-12-31","plan":"Admin"}).execute(); st.success("Admin password changed.")
        else:
            user=get_user(current_user)
            if not user or user["password"]!=hash_pw(old_pw): st.error("Current password wrong.")
            else: supabase.table("users").update({"password":hash_pw(new_pw2)}).eq("username",current_user).execute(); st.success("Password changed.")
    st.stop()
if page=="Admin Panel" and is_admin:
    st.title("Admin Panel - Activate Customers")
    users=supabase.table("users").select("*").execute().data
    if users:
        udf=pd.DataFrame([u for u in users if not str(u.get("username","")).startswith("__")])
        for col in ["username","full_name","phone","email","occupation","organization","location","id_number","expiry","plan"]:
            if col not in udf: udf[col]=""
        for idx,row in udf.iterrows():
            parts=str(row.get("plan","")).split("|")
            if len(parts)>=8:
                udf.at[idx,"plan"]=parts[0]
                for col,val in zip(["full_name","phone","email","occupation","organization","location","id_number"],parts[1:8]):
                    if not str(udf.at[idx,col]).strip(): udf.at[idx,col]=val
        udf=udf[["username","full_name","phone","email","occupation","organization","location","id_number","expiry","plan"]]
        st.header("All Registered Users - Contacts and Full Details"); st.dataframe(udf,use_container_width=True); st.download_button("Download All Users Contacts CSV",udf.to_csv(index=False).encode(),"darfosapp_users_contacts.csv","text/csv")
    else:
        st.info("No users yet.")
    activate_user=st.text_input("Customer Username to Activate")
    if st.button("Activate Pro 30 Days"):
        user=get_user(activate_user)
        if not user: st.error("User not found.")
        else:
            new_expiry=str(max(date.today(),date.fromisoformat(user["expiry"]))+timedelta(days=30))
            supabase.table("users").update({"expiry":new_expiry,"plan":"Pro"}).eq("username",activate_user).execute()
            st.success(f"{activate_user} Pro until {new_expiry}")
    st.header("Reset Customer Password")
    reset_user=st.text_input("Customer Username for Password Reset")
    temp_pw=st.text_input("Temporary Password",type="password")
    if st.button("Reset Password"):
        if not get_user(reset_user): st.error("User not found.")
        elif len(temp_pw)<6: st.error("Temporary password at least 6 characters.")
        else:
            supabase.table("users").update({"password":hash_pw(temp_pw)}).eq("username",reset_user).execute()
            st.success(f"Password reset for {reset_user}. Give temporary password by WhatsApp only.")
    st.header("User Feedback")
    try:
        feedbacks=supabase.table("feedback").select("*").order("created_at",desc=True).execute().data
        if feedbacks: fdf=pd.DataFrame(feedbacks); st.dataframe(fdf,use_container_width=True); st.download_button("Download Feedback CSV",fdf.to_csv(index=False).encode(),"darfosapp_feedback.csv","text/csv")
        else: st.info("No feedback yet.")
    except Exception:
        fb_rows=[u for u in users if str(u.get("username","")).startswith("__feedback__")]
        if fb_rows:
            rows=[]
            for u in fb_rows:
                parts=str(u.get("plan","")).split("|")
                if len(parts)>=6: rows.append({"username":parts[1],"category":parts[2],"rating":parts[3],"phone":parts[4],"message":"|".join(parts[5:])})
            fdf=pd.DataFrame(rows); st.dataframe(fdf,use_container_width=True); st.download_button("Download Feedback CSV",fdf.to_csv(index=False).encode(),"darfosapp_feedback.csv","text/csv")
        else: st.info("No feedback yet.")
    st.header("Deactivate User Instantly"); deact_user=st.text_input("Customer Username to Deactivate")
    if st.button("Deactivate User"):
        if deact_user in [ADMIN_USERNAME,"admin"]: st.error("Cannot deactivate admin.")
        elif not get_user(deact_user): st.error("User not found.")
        else: supabase.table("users").update({"expiry":str(date.today()-timedelta(days=1))}).eq("username",deact_user).execute(); st.success(f"{deact_user} deactivated instantly.")
    st.header("Payment Proofs")
    try:
        pays=get_records("__payment__")
        if pays: st.dataframe(pd.DataFrame(pays,columns=["username","amount","txn_id","phone","screenshot","sha256","date"][:len(pays[0])]),use_container_width=True)
        else: st.info("No payment proofs yet.")
    except Exception: st.info("No payment proofs yet.")
    st.header("All Saved Cases")
    try:
        all_cases=get_records("__case__")
        if all_cases: st.dataframe(pd.DataFrame(all_cases,columns=["username","case_title","suspect","status","notes","date"][:len(all_cases[0])]),use_container_width=True)
        else: st.info("No cases yet.")
    except Exception: st.info("No cases yet.")
    st.header("Audit Trail - Login and Activity")
    try:
        audits=get_records("__audit__")
        if audits: st.dataframe(pd.DataFrame(audits[-100:],columns=["username","page_visited","date"][:len(audits[0])]),use_container_width=True)
        else: st.info("No audit trail yet.")
    except Exception: st.info("No audit trail yet.")
    st.header("Broadcast Announcement to All Users"); broadcast_msg=st.text_area("Announcement Message")
    if st.button("Send Broadcast"):
        if not broadcast_msg.strip(): st.error("Write announcement first.")
        else:
            try: save_record("__broadcast__",[str(date.today()),broadcast_msg]); st.success("Broadcast sent. All users will see it after login.")
            except Exception as e: st.error(f"Broadcast failed: {e}")
    st.header("Remove / Delete User"); remove_user=st.text_input("Customer Username to Remove"); confirm_remove=st.checkbox("I confirm remove this user permanently")
    if st.button("Remove User"):
        if remove_user in [ADMIN_USERNAME,"admin"]: st.error("Cannot remove admin.")
        elif not confirm_remove: st.error("Tick confirm first.")
        elif not get_user(remove_user): st.error("User not found.")
        else: supabase.table("users").delete().eq("username",remove_user).execute(); st.success(f"User {remove_user} removed.")
    st.stop()
if page=="Pay / Renew":
    st.title("💳 Pay / Renew DARFOSAPP Pro")
    st.subheader(f"GHc {PRICE} for 30 days")
    st.write("Free trial is 3 days. Pro gives full fraud, digital and mobile forensic tools for 30 days.")
    st.header("How to Pay")
    st.write("1. Send MoMo to the number below.")
    st.write("2. Use your DARFOSAPP username as reference.")
    st.write("3. Send payment screenshot on WhatsApp.")
    st.write("4. Admin will activate your account for 30 days.")
    st.code(f"MoMo Number: {MOMO_NUMBER}\nName: DARKWAH BOATENG\nAmount: GHc {PRICE}")
    st.write(f"Your username: {current_user}")
    st.link_button("Chat on WhatsApp to Activate", "https://wa.me/233246963816?text=I%20have%20paid%20for%20DARFOSAPP%20Pro")
    st.warning("Do not send your password to anybody. Admin only needs your username and payment screenshot.")
    st.stop()
if page=="Extract From Device":
    st.title("📲 Extract From Digital Device")
    st.write("1. Download retriever. 2. Phone ON unlocked USB debugging ON. 3. Connect USB Allow. 4. Run python darfos_retriever.py. 5. Upload evidence zip to Analyzer/Imaging.")
    st.download_button("Download DARFOS Retriever darfos_retriever.py",RETRIEVER_CODE.encode(),"darfos_retriever.py","text/x-python")
    st.warning("Only devices you own or have consent/court order for. Act 843, Act 1038.")
    st.info("Phone switched off cannot be imaged by ADB.")
    st.stop()
if page=="Compliance & Ghana Law":
    st.title("⚖️ Compliance & Ghana Law")
    st.write("DARFOSAPP must be used lawfully. Only investigate data and devices you own, or you have consent, employer authority, or court order for.")
    st.header("Ghana Laws")
    st.subheader("Act 843 - Data Protection Act, 2012")
    st.write("Personal data must be processed lawfully, fairly and securely. Do not collect, share or keep personal data without lawful basis. Protect contacts, SMS, calls and location data.")
    st.subheader("Act 1038 - Cybersecurity Act, 2020")
    st.write("No unauthorized access to computer systems, phones, accounts or data. Hacking, password guessing and bypassing security without authority is an offence.")
    st.subheader("Ghana Cyber Security Act, 2020 (Act 1038) - Compliance")
    st.write("Cyber Security Authority (CSA) regulates cybersecurity in Ghana. Investigators must not access systems, phones, email, MoMo or accounts without authority. Protect evidence from alteration, report cyber incidents through proper channels, keep chain of custody, use strong passwords and 2-step verification, and only share findings with authorized persons. Unauthorized access, interception, data interference and system interference can be offences.")
    st.write("DARFOSAPP compliance: lawful authority checkbox, hashed passwords, account expiry, admin activation, SHA-256/MD5 hash, chain of custody, audit/report records and privacy notice.")
    st.subheader("NRCD 323 - Evidence Act, 1975")
    st.write("Electronic evidence must be authentic and reliable. Record hash value, chain of custody, investigator, date, device and authority so evidence can be trusted in court.")
    st.subheader("Act 29 - Criminal Offences Act, 1960")
    st.write("Stealing, fraud, forgery and false accounting are criminal offences. Preserve evidence and report suspected crime to police or management.")
    st.subheader("Act 772 - Electronic Transactions Act, 2008")
    st.write("Electronic records and signatures can be used when they are reliable, accessible and properly preserved.")
    st.header("International Standards")
    st.subheader("ISO/IEC 27037")
    st.write("Identify, collect, acquire and preserve digital evidence without altering original evidence.")
    st.subheader("NIST SP 800-86")
    st.write("Collection, examination, analysis and reporting of digital forensic evidence.")
    st.subheader("ACPO Principles")
    st.write("1. Do not alter original data. 2. Only competent persons should access original. 3. Keep audit trail. 4. Investigator is responsible for actions taken.")
    st.header("Investigator Checklist")
    st.write("Record case number, owner, device, IMEI/serial, authority, investigator, date/time, hash before and after, tools used, findings and recommendation.")
    st.warning("If you do not have authority, stop. Get consent or court order first.")
    st.stop()
if page=="Digital Forensic Imaging":
    st.title("💿 Digital Forensic Imaging")
    st.write("Create a forensic image manifest and hash so you can prove evidence was not altered. NRCD 323, ISO/IEC 27037.")
    st.header("How it works")
    st.write("1. Fill case, owner, device and authority. 2. Tick lawful authority. 3. Upload evidence zip/image. 4. Download manifest CSV, JSON and PDF. 5. Later upload same file in Verify section and paste SHA-256 to prove it matches.")
    st.warning("Work on copy. Do not alter original evidence.")
    img_case=st.text_input("Case Number"); img_owner=st.text_input("Device Owner"); img_device=st.text_input("Device Model Serial IMEI")
    img_authority=st.selectbox("Authority",["Owner Consent","Court Order","Employer Authority","Law Enforcement Request","Own Device"])
    img_investigator=st.text_input("Investigator",value=current_user)
    if not st.checkbox("Lawful authority and do-not-alter-original confirmed"): st.stop()
    image_file=st.file_uploader("Upload evidence image",type=None,key="forensic_image")
    if image_file:
        data=image_file.getvalue(); sha256=hashlib.sha256(data).hexdigest(); md5=hashlib.md5(data).hexdigest()
        st.code(f"WHOLE IMAGE SHA-256: {sha256}\nMD5: {md5}")
        manifest_files=[]
        if image_file.name.lower().endswith(".zip"):
            zf=zipfile.ZipFile(io.BytesIO(data))
            for info in zf.infolist():
                content=zf.read(info.filename) if info.file_size<50000000 else b""
                manifest_files.append({"file":info.filename,"size":info.file_size,"sha256":hashlib.sha256(content).hexdigest() if content else "large","md5":hashlib.md5(content).hexdigest() if content else "large"})
        else: manifest_files.append({"file":image_file.name,"size":len(data),"sha256":sha256,"md5":md5})
        mdf=pd.DataFrame(manifest_files); st.dataframe(mdf,use_container_width=True)
        manifest_csv=f"Case,{img_case}\nOwner,{img_owner}\nDevice,{img_device}\nAuthority,{img_authority}\nInvestigator,{img_investigator}\nImage,{image_file.name}\nSize,{len(data)}\nWHOLE IMAGE SHA-256,{sha256}\nWHOLE IMAGE MD5,{md5}\n\n"+mdf.to_csv(index=False)
        st.download_button("Download Manifest CSV",manifest_csv.encode(),"darfos_image_manifest.csv","text/csv")
        manifest={"case":img_case,"owner":img_owner,"device":img_device,"authority":img_authority,"investigator":img_investigator,"image":image_file.name,"size":len(data),"sha256":sha256,"md5":md5,"files":manifest_files}
        st.download_button("Download Manifest JSON",json.dumps(manifest,indent=2).encode(),"darfos_image_manifest.json","application/json")
        buf=io.BytesIO(); pdf=canvas.Canvas(buf,pagesize=A4); y=800
        pdf.setFont("Helvetica-Bold",18); pdf.drawString(50,y,"DARFOSAPP 7.14 Imaging Report"); y-=30; pdf.setFont("Helvetica",11)
        for line in [f"Case: {img_case}",f"Owner: {img_owner}",f"Device: {img_device}",f"Authority: {img_authority}",f"Investigator: {img_investigator}",f"Image: {image_file.name}",f"Size: {len(data)}"]:
            pdf.drawString(50,y,line[:100]); y-=18
        pdf.drawString(50,y,"SHA-256:"); y-=15; pdf.setFont("Helvetica",8); pdf.drawString(50,y,sha256); y-=20; pdf.setFont("Helvetica",11); pdf.drawString(50,y,f"MD5: {md5}")
        pdf.save(); buf.seek(0); st.download_button("Download Imaging PDF",buf,"darfos_imaging_report.pdf","application/pdf")
    st.header("Verify Image")
    st.write("Paste SHA-256 from manifest, upload same image again. VERIFIED means hash matches and image not altered.")
    expected=st.text_input("Paste expected WHOLE IMAGE SHA-256")
    verify=st.file_uploader("Upload image again to verify",type=None,key="verify_image")
    if verify and expected:
        actual=hashlib.sha256(verify.getvalue()).hexdigest(); st.code(actual)
        if actual.lower()==expected.strip().lower():
            st.success("VERIFIED: Hash matches. Image not altered.")
        else:
            st.error("FAILED: Hash does not match.")
    st.stop()
if page=="Digital Forensics":
    st.title("💻 Digital Forensics")
    st.write("Examine computer files and logs lawfully. Only files you own, or you have consent, employer authority, or court order for.")
    st.header("1. File Hash and Examination")
    st.write("Upload evidence file below. DARFOSAPP calculates MD5, SHA1 and SHA-256, shows file signature hex, and readable text preview.")
    st.write("Record hash before analysis. If hash changes later, file has been altered.")
    ev=st.file_uploader("Upload evidence file",type=None)
    if ev:
        data=ev.getvalue()
        st.write(f"File name: {ev.name}")
        st.write(f"File size: {len(data)} bytes")
        st.code(f"MD5 {hashlib.md5(data).hexdigest()}\nSHA1 {hashlib.sha1(data).hexdigest()}\nSHA256 {hashlib.sha256(data).hexdigest()}")
        st.subheader("File signature first bytes")
        st.code(data[:512].hex(" "))
        st.subheader("Readable text preview")
        st.text(data[:2000].decode(errors="ignore"))
    st.header("2. Log Analysis")
    st.write("Upload log CSV with headings username, ip, date. DARFOSAPP shows records and most frequent IP addresses.")
    st.write("Look for night login, foreign IP, repeated failed login, same user from many IPs, and deleted or changed records.")
    log=st.file_uploader("Upload log CSV username,ip,date",type=["csv"])
    if log:
        ldf=pd.read_csv(log)
        ldf.columns=[c.strip().lower() for c in ldf.columns]
        st.dataframe(ldf,use_container_width=True)
        if "ip" in ldf:
            st.subheader("Most frequent IP addresses")
            st.dataframe(ldf["ip"].value_counts().head(20))
        if "username" in ldf:
            st.subheader("Most frequent users")
            st.dataframe(ldf["username"].value_counts().head(20))
    st.header("3. Evidence Checklist")
    st.write("Record case, owner, device, authority, investigator, date/time, file name, hash, tools, findings and recommendation. Keep original unchanged, work on copy.")
    st.stop()
if page=="Mobile Forensics":
    st.title("📱 Mobile Forensics")
    st.write("Use only on phone you own, or you have owner consent, employer authority, or court order. Act 843 and Act 1038 apply.")
    st.header("1. IMEI Checker")
    st.write("Dial *#06# on phone to see IMEI. IMEI is 15 digits and identifies the phone.")
    imei=st.text_input("IMEI 15 digits")
    if imei:
        d=re.sub(r"\D","",imei)
        st.write(f"Digits entered: {len(d)}")
        if len(d)==15:
            total=0
            for i,ch in enumerate(d):
                n=int(ch)
                if i%2==1:
                    n=n*2
                    if n>9: n=n-9
                total+=n
            if total%10==0:
                st.success("IMEI length and check digit are valid.")
            else:
                st.warning("IMEI is 15 digits but check digit may be wrong. Recheck number.")
            st.write(f"TAC first 8 digits: {d[:8]}")
            st.write(f"Serial next 6 digits: {d[8:14]}")
        else:
            st.error("IMEI must be exactly 15 digits.")
    st.header("2. Ghana Phone Number Checker")
    phone=st.text_input("Ghana number")
    if phone:
        p=re.sub(r"\D","",phone)
        if p.startswith("233"):
            p="0"+p[3:]
        networks={"024":"MTN","054":"MTN","055":"MTN","059":"MTN","025":"MTN","020":"Telecel","050":"Telecel","027":"AirtelTigo","057":"AirtelTigo","026":"AirtelTigo","056":"AirtelTigo"}
        st.write(f"Clean number: {p}")
        st.write(f"Network by prefix: {networks.get(p[:3],'Unknown')}")
        st.warning("Number may have ported to another network, prefix is only first indication.")
    st.header("3. How to Extract Phone Evidence")
    st.write("1. Phone must be ON and unlocked. Switched off phone cannot be extracted by ADB.")
    st.write("2. Turn on Developer Options and USB Debugging.")
    st.write("3. Connect USB cable, select File Transfer, tap Always Allow and Allow.")
    st.write("4. Double-click DARFOS_Retriever.bat on Desktop.")
    st.write("5. Upload evidence zip to Mobile Image Analyzer and Digital Forensic Imaging.")
    st.write("6. Record SHA-256 hash and chain of custody.")
    st.header("4. Deleted WhatsApp Messages")
    st.write("Check WhatsApp Databases folder for msgstore.db.crypt files and dates. Older backup may contain deleted messages that newer backup does not.")
    st.write("Deleted messages may also remain in thumbnails, media folder, notifications, or the other person's phone.")
    st.write("WhatsApp database is encrypted. Without the key from the phone, DARFOSAPP cannot break encryption.")
    st.warning("Do not install unknown recovery apps on evidence phone. They can overwrite deleted data.")
    st.header("5. Evidence Checklist")
    st.write("Record case number, owner, phone model, IMEI, serial, authority, investigator, date/time, extraction method, zip name, SHA-256, MD5, findings and recommendation.")
    st.stop()
if page=="Mobile Image Analyzer":
    st.title("📱 Mobile Image Analyzer")
    case_no=st.text_input("Case Number"); owner=st.text_input("Device Owner")
    authority=st.selectbox("Authority",["Owner Consent","Court Order","Employer Authority","Law Enforcement Request","Own Device"])
    investigator=st.text_input("Investigator",value=current_user)
    if not st.checkbox("Lawful authority Act 843 Act 1038 ISO 27037 NRCD 323"): st.stop()
    img=st.file_uploader("Upload mobile zip/tar",type=None); keyword=st.text_input("Keyword",value="payment")
    if img:
        data=img.getvalue(); st.code(f"SHA-256 {hashlib.sha256(data).hexdigest()}\nMD5 {hashlib.md5(data).hexdigest()}")
        files=[]; hits=[]; phones=set(); emails=set(); contacts={}; texts={}
        if img.name.endswith(".zip"):
            zf=zipfile.ZipFile(io.BytesIO(data))
            for info in zf.infolist():
                files.append({"file":info.filename,"size":info.file_size})
                if info.file_size<20000000 and info.filename.lower().endswith((".txt",".csv",".log",".xml",".json",".html")):
                    text=zf.read(info.filename).decode(errors="ignore"); texts[info.filename]=text
                    if keyword.lower() in text.lower(): hits.append({"file":info.filename,"preview":text[:500]})
                    phones.update(re.findall(r"(?:\+233|0)[245]\d{8}",text))
                    emails.update(re.findall(r"[\w\.-]+@[\w\.-]+\.\w+",text))
                    for line in text.splitlines():
                        nm=re.search(r"(?:display_name|name)[=:]\s*([^,;]+)",line,re.I); pm=re.search(r"(?:number|phone|data1)[=:]\s*([+\d][\d\s-]{8,})",line,re.I)
                        if nm and pm: contacts[re.sub(r"\D","",pm.group(1))[-9:]]=nm.group(1).strip()
        if img.name.endswith((".tar",".tgz")) or img.name.endswith(".tar.gz"):
            tf=tarfile.open(fileobj=io.BytesIO(data))
            for m in tf.getmembers():
                files.append({"file":m.name,"size":m.size})
                if m.isfile() and m.size<20000000 and m.name.lower().endswith((".txt",".csv",".log",".xml",".json",".html")):
                    text=tf.extractfile(m).read().decode(errors="ignore"); texts[m.name]=text
                    if keyword.lower() in text.lower(): hits.append({"file":m.name,"preview":text[:500]})
                    phones.update(re.findall(r"(?:\+233|0)[245]\d{8}",text)); emails.update(re.findall(r"[\w\.-]+@[\w\.-]+\.\w+",text))
        fdf=pd.DataFrame(files); st.dataframe(fdf,use_container_width=True)
        if len(fdf):
            fdf["type"]=fdf["file"].astype(str).str.rsplit(".",n=1).str[-1].str.lower()
            st.plotly_chart(px.bar(fdf["type"].value_counts().head(10).reset_index(),x="type",y="count",title="Files in Image by Type"),use_container_width=True)
            st.metric("Files in Image",len(fdf))
        deleted=fdf[fdf["file"].str.contains("deleted|trash|thumbnail|database",case=False,na=False)] if len(fdf) else fdf
        c1,c2,c3,c4=st.columns(4); c1.metric("Phone Numbers",len(phones)); c2.metric("Emails",len(emails)); c3.metric("Keyword Hits",len(hits)); c4.metric("Deleted Scan Files",len(deleted))
        rows=[{"Name":contacts.get(re.sub(r"\D","",p)[-9:],"Unknown"),"Phone":p} for p in sorted(phones)]
        with st.expander("Show Phone Numbers with Names"): st.dataframe(pd.DataFrame(rows),use_container_width=True)
        st.write(sorted(emails))
        buf=io.BytesIO(); pdf=canvas.Canvas(buf,pagesize=A4); y=800; pdf.setFont("Helvetica-Bold",18); pdf.drawString(50,y,"DARFOSAPP Mobile Report"); y-=30; pdf.setFont("Helvetica",11)
        for line in [f"Case {case_no}",f"Owner {owner}",f"Authority {authority}",f"Investigator {investigator}",f"File {img.name}",f"Files {len(fdf)}",f"Phones {len(phones)}",f"Emails {len(emails)}",f"Hits {len(hits)}",f"Deleted {len(deleted)}"]:
            pdf.drawString(50,y,line); y-=18
        pdf.save(); buf.seek(0); st.download_button("Download Mobile Report PDF",buf,"darfos_mobile_report.pdf","application/pdf")
        search=st.text_input("Search SMS Call WA Deleted Battery Location")
        for fname,ftext in texts.items():
            if any(k in fname.lower() for k in ["sms","call","wa","contacts","deleted","trash","thumbnail","database","battery","location"]):
                lines=[ln for ln in ftext.splitlines() if search.lower() in ln.lower()][:100]
                with st.expander(fname):
                    for ln in lines: st.text(ln[:300])
    st.stop()
if page=="Case Management":
    st.title("Case Management"); case_name=st.text_input("Case"); suspect=st.text_input("Suspect"); notes=st.text_area("Notes")
    if st.button("Add"): st.session_state.cases.append({"date":str(datetime.now()),"case":case_name,"suspect":suspect,"notes":notes})
    if st.session_state.cases: st.dataframe(pd.DataFrame(st.session_state.cases),use_container_width=True)
    st.stop()
sample=pd.DataFrame({"supplier":["ABC Ltd","XYZ Ltd","ABC Ltd","Kofi Ventures","Ama Supplies","XYZ Ltd"],"amount":[1250,3400,1250,9999,5000,10000],"date":["2026-12-01","2026-12-01","2026-12-01","2026-12-02","2026-12-02","2026-12-05"],"invoice_no":[1001,1002,1001,1004,1005,1006],"entered_by":["ama","kofi","ama","kofi","ama","kofi"]})
st.title("🔍 DARFOSAPP Version 7.29")
uploaded=st.file_uploader("Upload Excel or CSV supplier,amount,date",type=["csv","xlsx","xls"]) if is_active or is_admin else None
st.caption("Excel improvement: accepts CSV/XLSX/XLS, cleans GHc/commas in amount, and recognises columns like Supplier Name, Amount Paid, Transaction Date.")
df=pd.read_csv(uploaded) if uploaded and uploaded.name.endswith(".csv") else pd.read_excel(uploaded) if uploaded else sample.copy()
df.columns=[c.strip().lower().replace(" ","_") for c in df.columns]
df=df.rename(columns={"supplier_name":"supplier","vendor":"supplier","payee":"supplier","amount_paid":"amount","value":"amount","total":"amount","transaction_date":"date","payment_date":"date","invoice_number":"invoice_no"})
if "supplier" not in df: df["supplier"]="Unknown"
df["amount"]=pd.to_numeric(df["amount"].astype(str).str.replace("GHc","",regex=False).str.replace(",","",regex=False),errors="coerce"); df["date"]=pd.to_datetime(df["date"],errors="coerce",dayfirst=True); df=df.dropna(subset=["amount","date"])
duplicates=df[df.duplicated(subset=["supplier","amount","date"],keep=False)]
flagged=df[(df["amount"]%1000==0)|((df["amount"]>=9000)&(df["amount"]<10000))]
weekend=df[df["date"].dt.weekday>=5]
same=df[df.duplicated(subset=["amount"],keep=False)]
df["z_score"]=(df["amount"]-df["amount"].mean())/(df["amount"].std() or 1)
outliers=df[abs(df["z_score"])>2]
def risk_row(r):
    s=0; reasons=[]
    if r["amount"]%1000==0: s+=20; reasons.append("Round")
    if 9000<=r["amount"]<10000: s+=25; reasons.append("Below limit")
    if r["date"].weekday()>=5: s+=20; reasons.append("Weekend")
    if abs(r["z_score"])>2: s+=25; reasons.append("Outlier")
    return pd.Series({"risk_score":min(s,100),"risk_reasons":", ".join(reasons)})
risk=pd.concat([df,df.apply(risk_row,axis=1)],axis=1); high=risk[risk["risk_score"]>=40]
def show(title,data):
    st.header(title)
    st.write(f"Records: {len(data)}")
    if len(data):
        st.dataframe(data, use_container_width=True)
    else:
        st.success("None found")
if page=="Dashboard":
    c1,c2,c3,c4=st.columns(4); c1.metric("Payments",len(df)); c2.metric("Total GHc",f"{df.amount.sum():,.2f}"); c3.metric("Highest",f"{df.amount.max():,.2f}"); c4.metric("High Risk",len(high)); st.dataframe(df,use_container_width=True)
    st.subheader("Dashboard Charts")
    sup=df.groupby("supplier")["amount"].sum().reset_index().sort_values("amount",ascending=False).head(10)
    st.plotly_chart(px.bar(sup,x="supplier",y="amount",title="Top Suppliers by Amount"),use_container_width=True)
    daily=df.groupby("date")["amount"].sum().reset_index()
    st.plotly_chart(px.line(daily,x="date",y="amount",markers=True,title="Payments by Date"),use_container_width=True)
    testdf=pd.DataFrame({"Test":["Duplicates","Round/Threshold","Weekend","Same Amount","High Risk"],"Records":[len(duplicates),len(flagged),len(weekend),len(same),len(high)]})
    st.plotly_chart(px.bar(testdf,x="Test",y="Records",title="Fraud Test Results"),use_container_width=True)
elif page=="Risk Score": show("Risk Score",risk.sort_values("risk_score",ascending=False))
elif page=="Benford's Law Test":
    first=[int(str(abs(a)).replace(".","").lstrip("0")[0]) for a in df.amount if str(abs(a)).replace(".","").lstrip("0")]
    cnt=collections.Counter(first); exp={1:30.1,2:17.6,3:12.5,4:9.7,5:7.13,6:6.7,7:5.8,8:5.1,9:4.6}
    bdf=pd.DataFrame([{"Digit":d,"Actual %":round(cnt.get(d,0)/len(first)*100,1),"Expected %":exp[d]} for d in range(1,10)])
    st.dataframe(bdf,use_container_width=True); st.plotly_chart(px.bar(bdf,x="Digit",y=["Actual %","Expected %"],barmode="group"),use_container_width=True)
elif page=="Duplicate Test": show("Duplicates",duplicates)
elif page=="Round & Threshold": show("Round & Threshold",flagged)
elif page=="Weekend & Night": show("Weekend",weekend)
elif page=="Split Payment":
    g=df.groupby(["supplier","date"])["amount"].agg(["count","sum"]).reset_index(); show("Split",g[(g["count"]>1)&(g["sum"]>=8000)])
elif page=="Same Amount": show("Same Amount",same)
elif page=="Supplier Concentration":
    s=df.groupby("supplier")["amount"].agg(["count","sum","max"]).reset_index(); st.dataframe(s,use_container_width=True); st.plotly_chart(px.pie(s,names="supplier",values="sum"),use_container_width=True)
elif page=="Missing Sequence":
    if "invoice_no" in df:
        nums=sorted(df.invoice_no.dropna().astype(int).unique()); st.write([n for n in range(min(nums),max(nums)+1) if n not in nums])
elif page=="High Value & Outlier": show("Top 10",df.sort_values("amount",ascending=False).head(10)); show("Outliers",outliers)
elif page=="Negative & Reversal": show("Negative",df[df.amount<0])
elif page=="New & Dormant Supplier": st.dataframe(df.groupby("supplier")["date"].min().reset_index(),use_container_width=True)
elif page in ["Payroll Fraud","Procurement Fraud","Journal Fraud","Ghana Tax & MoMo"]:
    st.header(page); st.info("Upload file with extra columns for this test."); st.dataframe(df,use_container_width=True)
    for col in ["bank_account","phone","staff_id","momo_number"]:
        if col in df: show("Duplicate "+col,df[df.duplicated(subset=[col],keep=False)])
elif page=="Download Report":
    report_case=st.text_input("Case Number",key="report_case"); report_investigator=st.text_input("Investigator Name",value=current_user,key="report_inv")
    buf=io.BytesIO()
    with pd.ExcelWriter(buf,engine="openpyxl") as w:
        df.to_excel(w,sheet_name="All Data",index=False); duplicates.to_excel(w,sheet_name="Duplicates",index=False); flagged.to_excel(w,sheet_name="Round",index=False); weekend.to_excel(w,sheet_name="Weekend",index=False); high.to_excel(w,sheet_name="High Risk",index=False)
    buf.seek(0); st.download_button("Excel Report",buf,"darfosapp_report.xlsx")
    buf2=io.BytesIO(); pdf=canvas.Canvas(buf2,pagesize=A4); pdf.setFont("Helvetica-Bold",18); pdf.drawString(50,800,"DARFOSAPP Investigation Report"); pdf.setFont("Helvetica",11); pdf.drawString(50,770,f"Case: {report_case} Investigator: {report_investigator} Date: {date.today()}"); pdf.drawString(50,750,f"Payments {len(df)} Total GHc {df.amount.sum():,.2f} High Risk {len(high)} Duplicates {len(duplicates)} Round {len(flagged)} Weekend {len(weekend)}"); pdf.drawString(50,730,"Developed by DARKWAH BOATENG - Fraud Investigator (GAFM), CITLFA-Ghana"); pdf.save(); buf2.seek(0)
    st.download_button("PDF Report",buf2,"darfosapp_report.pdf","application/pdf")
    st.download_button("High Risk CSV",high.to_csv(index=False).encode(),"high_risk.csv","text/csv")

# ============================================================
# EXPANDED GUIDANCE SECTIONS - DARFOSAPP 7.14
# ============================================================

def fraud_guidance():
    st.header("Fraud Investigation Guidance")
    st.write("1. Record case number and investigator name.")
    st.write("2. Record authority: consent, employer authority or court order.")
    st.write("3. Photograph device or document before handling.")
    st.write("4. Calculate SHA-256 hash before analysis.")
    st.write("5. Work only on copy, preserve original evidence.")
    st.write("6. Record date, time and person handling evidence.")
    st.write("7. Check supplier, amount, date and entered_by fields.")
    st.write("8. Check duplicate, round amount and threshold patterns.")
    st.write("9. Check weekend, night and month-end activity.")
    st.write("10. Check split payments below approval limit.")
    st.write("11. Check same amount to different suppliers.")
    st.write("12. Check missing invoice or cheque sequence.")
    st.write("13. Check high value and outlier transactions.")
    st.write("14. Check negative and reversal entries.")
    st.write("15. Check new and dormant supplier activity.")
    st.write("16. Compare purchase order, goods received and invoice.")
    st.write("17. Verify bank account and MoMo number ownership.")
    st.write("18. Verify staff exit date against payment date.")
    st.write("19. Verify VAT and withholding tax calculation.")
    st.write("20. Document every finding with evidence reference.")
    st.write("21. Save Excel, PDF and CSV reports with hash.")
    st.write("22. Verify hash again before report submission.")
    st.write("23. Sign chain of custody form.")
    st.write("24. Store original evidence securely.")
    st.write("25. Give recommendation and next investigation step.")
    return True

def payroll_guidance():
    st.header("Payroll Fraud Guidance")
    st.write("1. Record case number and investigator name.")
    st.write("2. Record authority: consent, employer authority or court order.")
    st.write("3. Photograph device or document before handling.")
    st.write("4. Calculate SHA-256 hash before analysis.")
    st.write("5. Work only on copy, preserve original evidence.")
    st.write("6. Record date, time and person handling evidence.")
    st.write("7. Check supplier, amount, date and entered_by fields.")
    st.write("8. Check duplicate, round amount and threshold patterns.")
    st.write("9. Check weekend, night and month-end activity.")
    st.write("10. Check split payments below approval limit.")
    st.write("11. Check same amount to different suppliers.")
    st.write("12. Check missing invoice or cheque sequence.")
    st.write("13. Check high value and outlier transactions.")
    st.write("14. Check negative and reversal entries.")
    st.write("15. Check new and dormant supplier activity.")
    st.write("16. Compare purchase order, goods received and invoice.")
    st.write("17. Verify bank account and MoMo number ownership.")
    st.write("18. Verify staff exit date against payment date.")
    st.write("19. Verify VAT and withholding tax calculation.")
    st.write("20. Document every finding with evidence reference.")
    st.write("21. Save Excel, PDF and CSV reports with hash.")
    st.write("22. Verify hash again before report submission.")
    st.write("23. Sign chain of custody form.")
    st.write("24. Store original evidence securely.")
    st.write("25. Give recommendation and next investigation step.")
    return True

def procurement_guidance():
    st.header("Procurement Fraud Guidance")
    st.write("1. Record case number and investigator name.")
    st.write("2. Record authority: consent, employer authority or court order.")
    st.write("3. Photograph device or document before handling.")
    st.write("4. Calculate SHA-256 hash before analysis.")
    st.write("5. Work only on copy, preserve original evidence.")
    st.write("6. Record date, time and person handling evidence.")
    st.write("7. Check supplier, amount, date and entered_by fields.")
    st.write("8. Check duplicate, round amount and threshold patterns.")
    st.write("9. Check weekend, night and month-end activity.")
    st.write("10. Check split payments below approval limit.")
    st.write("11. Check same amount to different suppliers.")
    st.write("12. Check missing invoice or cheque sequence.")
    st.write("13. Check high value and outlier transactions.")
    st.write("14. Check negative and reversal entries.")
    st.write("15. Check new and dormant supplier activity.")
    st.write("16. Compare purchase order, goods received and invoice.")
    st.write("17. Verify bank account and MoMo number ownership.")
    st.write("18. Verify staff exit date against payment date.")
    st.write("19. Verify VAT and withholding tax calculation.")
    st.write("20. Document every finding with evidence reference.")
    st.write("21. Save Excel, PDF and CSV reports with hash.")
    st.write("22. Verify hash again before report submission.")
    st.write("23. Sign chain of custody form.")
    st.write("24. Store original evidence securely.")
    st.write("25. Give recommendation and next investigation step.")
    return True

def journal_guidance():
    st.header("Journal Fraud Guidance")
    st.write("1. Record case number and investigator name.")
    st.write("2. Record authority: consent, employer authority or court order.")
    st.write("3. Photograph device or document before handling.")
    st.write("4. Calculate SHA-256 hash before analysis.")
    st.write("5. Work only on copy, preserve original evidence.")
    st.write("6. Record date, time and person handling evidence.")
    st.write("7. Check supplier, amount, date and entered_by fields.")
    st.write("8. Check duplicate, round amount and threshold patterns.")
    st.write("9. Check weekend, night and month-end activity.")
    st.write("10. Check split payments below approval limit.")
    st.write("11. Check same amount to different suppliers.")
    st.write("12. Check missing invoice or cheque sequence.")
    st.write("13. Check high value and outlier transactions.")
    st.write("14. Check negative and reversal entries.")
    st.write("15. Check new and dormant supplier activity.")
    st.write("16. Compare purchase order, goods received and invoice.")
    st.write("17. Verify bank account and MoMo number ownership.")
    st.write("18. Verify staff exit date against payment date.")
    st.write("19. Verify VAT and withholding tax calculation.")
    st.write("20. Document every finding with evidence reference.")
    st.write("21. Save Excel, PDF and CSV reports with hash.")
    st.write("22. Verify hash again before report submission.")
    st.write("23. Sign chain of custody form.")
    st.write("24. Store original evidence securely.")
    st.write("25. Give recommendation and next investigation step.")
    return True

def tax_momo_guidance():
    st.header("Ghana Tax and MoMo Guidance")
    st.write("1. Record case number and investigator name.")
    st.write("2. Record authority: consent, employer authority or court order.")
    st.write("3. Photograph device or document before handling.")
    st.write("4. Calculate SHA-256 hash before analysis.")
    st.write("5. Work only on copy, preserve original evidence.")
    st.write("6. Record date, time and person handling evidence.")
    st.write("7. Check supplier, amount, date and entered_by fields.")
    st.write("8. Check duplicate, round amount and threshold patterns.")
    st.write("9. Check weekend, night and month-end activity.")
    st.write("10. Check split payments below approval limit.")
    st.write("11. Check same amount to different suppliers.")
    st.write("12. Check missing invoice or cheque sequence.")
    st.write("13. Check high value and outlier transactions.")
    st.write("14. Check negative and reversal entries.")
    st.write("15. Check new and dormant supplier activity.")
    st.write("16. Compare purchase order, goods received and invoice.")
    st.write("17. Verify bank account and MoMo number ownership.")
    st.write("18. Verify staff exit date against payment date.")
    st.write("19. Verify VAT and withholding tax calculation.")
    st.write("20. Document every finding with evidence reference.")
    st.write("21. Save Excel, PDF and CSV reports with hash.")
    st.write("22. Verify hash again before report submission.")
    st.write("23. Sign chain of custody form.")
    st.write("24. Store original evidence securely.")
    st.write("25. Give recommendation and next investigation step.")
    return True

def mobile_guidance():
    st.header("Mobile Forensics Guidance")
    st.write("1. Record case number and investigator name.")
    st.write("2. Record authority: consent, employer authority or court order.")
    st.write("3. Photograph device or document before handling.")
    st.write("4. Calculate SHA-256 hash before analysis.")
    st.write("5. Work only on copy, preserve original evidence.")
    st.write("6. Record date, time and person handling evidence.")
    st.write("7. Check supplier, amount, date and entered_by fields.")
    st.write("8. Check duplicate, round amount and threshold patterns.")
    st.write("9. Check weekend, night and month-end activity.")
    st.write("10. Check split payments below approval limit.")
    st.write("11. Check same amount to different suppliers.")
    st.write("12. Check missing invoice or cheque sequence.")
    st.write("13. Check high value and outlier transactions.")
    st.write("14. Check negative and reversal entries.")
    st.write("15. Check new and dormant supplier activity.")
    st.write("16. Compare purchase order, goods received and invoice.")
    st.write("17. Verify bank account and MoMo number ownership.")
    st.write("18. Verify staff exit date against payment date.")
    st.write("19. Verify VAT and withholding tax calculation.")
    st.write("20. Document every finding with evidence reference.")
    st.write("21. Save Excel, PDF and CSV reports with hash.")
    st.write("22. Verify hash again before report submission.")
    st.write("23. Sign chain of custody form.")
    st.write("24. Store original evidence securely.")
    st.write("25. Give recommendation and next investigation step.")
    return True

def imaging_guidance():
    st.header("Digital Imaging Guidance")
    st.write("1. Record case number and investigator name.")
    st.write("2. Record authority: consent, employer authority or court order.")
    st.write("3. Photograph device or document before handling.")
    st.write("4. Calculate SHA-256 hash before analysis.")
    st.write("5. Work only on copy, preserve original evidence.")
    st.write("6. Record date, time and person handling evidence.")
    st.write("7. Check supplier, amount, date and entered_by fields.")
    st.write("8. Check duplicate, round amount and threshold patterns.")
    st.write("9. Check weekend, night and month-end activity.")
    st.write("10. Check split payments below approval limit.")
    st.write("11. Check same amount to different suppliers.")
    st.write("12. Check missing invoice or cheque sequence.")
    st.write("13. Check high value and outlier transactions.")
    st.write("14. Check negative and reversal entries.")
    st.write("15. Check new and dormant supplier activity.")
    st.write("16. Compare purchase order, goods received and invoice.")
    st.write("17. Verify bank account and MoMo number ownership.")
    st.write("18. Verify staff exit date against payment date.")
    st.write("19. Verify VAT and withholding tax calculation.")
    st.write("20. Document every finding with evidence reference.")
    st.write("21. Save Excel, PDF and CSV reports with hash.")
    st.write("22. Verify hash again before report submission.")
    st.write("23. Sign chain of custody form.")
    st.write("24. Store original evidence securely.")
    st.write("25. Give recommendation and next investigation step.")
    return True

def compliance_guidance():
    st.header("Compliance and Ghana Law Guidance")
    st.write("1. Record case number and investigator name.")
    st.write("2. Record authority: consent, employer authority or court order.")
    st.write("3. Photograph device or document before handling.")
    st.write("4. Calculate SHA-256 hash before analysis.")
    st.write("5. Work only on copy, preserve original evidence.")
    st.write("6. Record date, time and person handling evidence.")
    st.write("7. Check supplier, amount, date and entered_by fields.")
    st.write("8. Check duplicate, round amount and threshold patterns.")
    st.write("9. Check weekend, night and month-end activity.")
    st.write("10. Check split payments below approval limit.")
    st.write("11. Check same amount to different suppliers.")
    st.write("12. Check missing invoice or cheque sequence.")
    st.write("13. Check high value and outlier transactions.")
    st.write("14. Check negative and reversal entries.")
    st.write("15. Check new and dormant supplier activity.")
    st.write("16. Compare purchase order, goods received and invoice.")
    st.write("17. Verify bank account and MoMo number ownership.")
    st.write("18. Verify staff exit date against payment date.")
    st.write("19. Verify VAT and withholding tax calculation.")
    st.write("20. Document every finding with evidence reference.")
    st.write("21. Save Excel, PDF and CSV reports with hash.")
    st.write("22. Verify hash again before report submission.")
    st.write("23. Sign chain of custody form.")
    st.write("24. Store original evidence securely.")
    st.write("25. Give recommendation and next investigation step.")
    return True


def benford_guidance():
    st.header("Benford Law Guidance")
    st.write("Step 1: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 2: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 3: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 4: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 5: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 6: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 7: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 8: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 9: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 10: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 11: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 12: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 13: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 14: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 15: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 16: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 17: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 18: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 19: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 20: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 21: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 22: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 23: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 24: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 25: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 26: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 27: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 28: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 29: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    st.write("Step 30: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Benford Law Guidance.")
    return True

def duplicate_guidance():
    st.header("Duplicate Payment Guidance")
    st.write("Step 1: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 2: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 3: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 4: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 5: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 6: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 7: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 8: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 9: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 10: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 11: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 12: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 13: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 14: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 15: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 16: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 17: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 18: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 19: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 20: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 21: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 22: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 23: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 24: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 25: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 26: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 27: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 28: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 29: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    st.write("Step 30: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Duplicate Payment Guidance.")
    return True

def risk_guidance():
    st.header("Risk Score Guidance")
    st.write("Step 1: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 2: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 3: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 4: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 5: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 6: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 7: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 8: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 9: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 10: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 11: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 12: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 13: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 14: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 15: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 16: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 17: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 18: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 19: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 20: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 21: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 22: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 23: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 24: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 25: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 26: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 27: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 28: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 29: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    st.write("Step 30: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Risk Score Guidance.")
    return True

def supplier_guidance():
    st.header("Supplier Concentration Guidance")
    st.write("Step 1: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 2: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 3: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 4: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 5: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 6: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 7: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 8: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 9: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 10: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 11: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 12: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 13: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 14: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 15: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 16: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 17: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 18: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 19: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 20: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 21: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 22: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 23: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 24: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 25: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 26: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 27: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 28: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 29: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    st.write("Step 30: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Supplier Concentration Guidance.")
    return True

def case_guidance():
    st.header("Case Management Guidance")
    st.write("Step 1: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 2: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 3: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 4: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 5: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 6: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 7: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 8: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 9: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 10: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 11: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 12: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 13: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 14: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 15: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 16: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 17: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 18: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 19: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 20: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 21: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 22: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 23: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 24: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 25: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 26: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 27: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 28: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 29: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    st.write("Step 30: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Case Management Guidance.")
    return True

def report_guidance():
    st.header("Report Writing Guidance")
    st.write("Step 1: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 2: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 3: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 4: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 5: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 6: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 7: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 8: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 9: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 10: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 11: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 12: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 13: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 14: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 15: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 16: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 17: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 18: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 19: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 20: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 21: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 22: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 23: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 24: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 25: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 26: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 27: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 28: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 29: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    st.write("Step 30: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Report Writing Guidance.")
    return True

def retriever_guidance():
    st.header("Retriever Extraction Guidance")
    st.write("Step 1: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 2: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 3: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 4: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 5: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 6: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 7: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 8: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 9: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 10: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 11: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 12: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 13: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 14: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 15: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 16: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 17: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 18: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 19: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 20: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 21: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 22: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 23: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 24: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 25: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 26: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 27: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 28: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 29: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    st.write("Step 30: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Retriever Extraction Guidance.")
    return True

def analyzer_guidance():
    st.header("Mobile Analyzer Guidance")
    st.write("Step 1: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 2: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 3: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 4: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 5: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 6: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 7: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 8: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 9: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 10: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 11: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 12: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 13: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 14: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 15: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 16: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 17: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 18: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 19: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 20: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 21: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 22: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 23: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 24: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 25: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 26: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 27: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 28: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 29: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    st.write("Step 30: document evidence, verify hash, record authority, investigator, date, finding and recommendation for Mobile Analyzer Guidance.")
    return True

st.caption("DARFOSAPP 7.14 | Developed by DARKWAH BOATENG")
