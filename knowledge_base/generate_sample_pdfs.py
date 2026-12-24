"""
Generates fictional sample college PDF documents for CampusMind AI.
All information is sample/demonstration data branded for:
"Mahendra College of Engineering (MCE)".
No real student personal data is included.

Run:
    python knowledge_base/generate_sample_pdfs.py
"""

from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable


OUTPUT_DIR = Path(__file__).resolve().parent


DOCUMENTS = [
    {
        "filename": "examination_schedule_and_rules.pdf",
        "title": "Examination Schedule and Controller of Examinations Rules (2026-2027)",
        "category": "Examination",
        "circular_no": "MCE/COE/2026/101",
        "date": "December 10, 2026",
        "sections": [
            (
                "1. Odd Semester End-Semester Examination Schedule (2026-2027)",
                [
                    "Theory examinations for B.Tech AI & Data Science, CSE, ECE, and IT begin on January 18, 2027 and conclude on February 2, 2027.",
                    "Practical and laboratory examinations will be conducted from January 4, 2027 to January 12, 2027. Detailed batch-wise lab schedules are posted on the department notice board.",
                    "Internal Assessment Test 1 (IAT-1) is held in September, IAT-2 in October, and Model Examination from December 14 to December 21, 2026.",
                    "Exam timings: Forenoon (FN) session runs from 9:30 AM to 12:30 PM. Afternoon (AN) session runs from 1:30 PM to 4:30 PM.",
                ],
            ),
            (
                "2. Examination Hall Rules and Hall Ticket",
                [
                    "Students must download and print their official hall ticket from the MCE Student Portal at least 3 days before the first examination.",
                    "Hall tickets are issued only to students who have cleared tuition/examination fees and satisfied the minimum attendance requirement.",
                    "Students must carry their college ID card and hall ticket to every examination and report 20 minutes before the start time.",
                    "Mobile phones, smartwatches, programmable calculators, and unauthorized written materials are strictly prohibited inside the examination hall.",
                    "No candidate is allowed to enter the exam hall more than 15 minutes after the commencement of the exam, nor leave during the first 60 minutes.",
                ],
            ),
            (
                "3. Internal Marks, Passing Criteria, and Revaluation",
                [
                    "Evaluation weightage: 40% Continuous Internal Assessment (CIA) and 60% End-Semester University Examination.",
                    "Minimum passing requirement: 45% in the End-Semester Examination and 50% aggregate (CIA + End-Semester) per theory course.",
                    "Students who wish to apply for photocopy of answer scripts must submit the request within 7 calendar days of result publication with a fee of Rs. 300 per paper.",
                    "Revaluation applications must be submitted within 5 days of receiving the photocopy, with a fee of Rs. 500 per paper. Revaluation results are published within 20 working days.",
                    "Arrear (supplementary) examination registration opens 10 days after result publication. Examination fee is Rs. 250 per theory paper and Rs. 350 per practical paper.",
                ],
            ),
            (
                "4. Controller of Examinations (COE) Contact",
                [
                    "Office Location: Administrative Block, Ground Floor, Room A-104.",
                    "Office Hours: Monday to Friday, 9:00 AM to 4:30 PM (Lunch: 1:00 PM to 1:45 PM).",
                    "Email: coe@mce-demo.edu.in | Phone: +91-427-2000-1010.",
                ],
            ),
        ],
        "table": [
            ["Event", "Dates", "Notes"],
            ["Model Examination", "Dec 14 - Dec 21, 2026", "Mandatory for all semesters"],
            ["Practical Exams", "Jan 4 - Jan 12, 2027", "Record notebook required"],
            ["Hall Ticket Download", "From Jan 13, 2027", "Via MCE Student Portal"],
            ["Theory Exams", "Jan 18 - Feb 2, 2027", "FN: 9:30 AM | AN: 1:30 PM"],
            ["Expected Results", "March 5, 2027", "Published on portal"],
        ],
    },
    {
        "filename": "attendance_policy.pdf",
        "title": "Academic Attendance Policy and Condonation Guidelines",
        "category": "Attendance",
        "circular_no": "MCE/ACAD/2026/104",
        "date": "November 28, 2026",
        "sections": [
            (
                "1. Minimum Attendance Requirement",
                [
                    "Every student must maintain a minimum of 75% overall attendance in each semester to be eligible to appear for End-Semester Examinations.",
                    "Attendance is calculated per course as well as overall from the first working day of the semester to the last working day.",
                    "Students with 75% and above attendance are eligible directly without any condonation requirement.",
                ],
            ),
            (
                "2. Condonation for Attendance Between 65% and 74.9%",
                [
                    "Students having attendance between 65% and 74.9% may apply for condonation ONLY on valid medical grounds or documented family emergencies.",
                    "A medical certificate issued by a registered medical practitioner along with hospital discharge summary or prescriptions must be submitted within 3 working days of returning to college.",
                    "The condonation fee is Rs. 1,000 per semester. Condonation is NOT automatically approved; it requires formal review and approval by the Head of Department (HOD) and the Principal.",
                    "Condonation can be availed a maximum of two times during the entire 4-year B.Tech degree program.",
                ],
            ),
            (
                "3. Shortage of Attendance Below 65% (Lack of Attendance)",
                [
                    "Students with attendance below 65% are strictly NOT eligible to appear for the End-Semester Examinations in that semester.",
                    "Such students must repeat the semester (re-do) along with the next regular batch. No condonation is granted below 65% under any circumstances.",
                ],
            ),
            (
                "4. On-Duty (OD) Leave",
                [
                    "On-Duty (OD) attendance is granted for representing the college in approved technical symposiums, hackathons, NSS/NCC camps, sports events, and placement drives.",
                    "Students must obtain prior written permission from their Faculty Advisor and HOD at least 2 working days before the event.",
                    "OD forms must include the event brochure and attendance certificate upon return. Maximum OD allowed is 10 working days per semester.",
                ],
            ),
            (
                "5. Checking Attendance Status",
                [
                    "Students can view daily subject-wise attendance in the MCE Student Portal under Academics > Attendance Tracker.",
                    "Monthly attendance shortage notices are sent to students and parents when attendance drops below 80%.",
                    "For attendance discrepancy corrections, contact the respective course faculty within 5 working days of the class date.",
                ],
            ),
        ],
    },
    {
        "filename": "fees_and_payment_procedures.pdf",
        "title": "Tuition Fees, Exam Fees, and Payment Procedures (2026-2027)",
        "category": "Fees",
        "circular_no": "MCE/FIN/2026/109",
        "date": "December 1, 2026",
        "sections": [
            (
                "1. Annual Fee Structure (B.Tech Programs - Demo Data)",
                [
                    "Tuition Fee (Government Quota): Rs. 55,000 per year.",
                    "Tuition Fee (Management Quota): Rs. 85,000 per year.",
                    "Development and Laboratory Fee: Rs. 15,000 per year.",
                    "Library and Digital Resources Fee: Rs. 5,000 per year.",
                    "Placement and Skill Training Fee (3rd & 4th Year): Rs. 6,000 per year.",
                    "University Examination Fee: Rs. 250 per theory paper and Rs. 350 per practical paper (payable each semester).",
                ],
            ),
            (
                "2. Payment Deadlines and Late Fees",
                [
                    "Odd Semester fee payment deadline: July 31, 2026 (without fine).",
                    "Even Semester fee payment deadline: January 10, 2027 (without fine).",
                    "Late fee penalty from 1 to 15 days after deadline: Rs. 500.",
                    "Late fee penalty from 16 to 30 days after deadline: Rs. 1,500.",
                    "Students with unpaid dues after 30 days past deadline must submit a written fee-extension request to the Principal's Office. Extension requests are NOT automatically approved.",
                ],
            ),
            (
                "3. Accepted Payment Methods",
                [
                    "Online Payment (Recommended): Log in to the MCE Student Portal > Finance > Pay Fees. UPI, Net Banking, Debit Cards, and Credit Cards are accepted.",
                    "NEFT / RTGS Bank Transfer: Use the virtual account number assigned to your student roll number on the portal. Keep the UTR reference number.",
                    "Demand Draft (DD): Drawn in favor of 'Mahendra College of Engineering' payable at Salem. Submit at Accounts Office Counter 2.",
                    "Cash payments above Rs. 2,000 are NOT accepted at the college accounts counter.",
                ],
            ),
            (
                "4. Receipts, Refunds, and Accounts Office Contact",
                [
                    "Digital fee receipts are generated automatically on the portal within 24 hours of successful online payment.",
                    "For failed transactions where the amount was debited, wait 3 to 5 working days for automatic reversal or email the transaction ID to accounts@mce-demo.edu.in.",
                    "Caution deposit refund is processed after final semester completion upon submitting the No-Dues Clearance Certificate.",
                    "Accounts Office Location: Administrative Block, First Floor, Room A-202. Timings: Monday to Friday, 9:30 AM to 4:00 PM.",
                ],
            ),
        ],
        "table": [
            ["Fee Component", "Amount (INR)", "Frequency"],
            ["Tuition Fee (Govt. Quota)", "Rs. 55,000", "Per Year"],
            ["Tuition Fee (Mgmt. Quota)", "Rs. 85,000", "Per Year"],
            ["Development & Lab Fee", "Rs. 15,000", "Per Year"],
            ["Library & Digital Fee", "Rs. 5,000", "Per Year"],
            ["Placement Training (Yr 3-4)", "Rs. 6,000", "Per Year"],
            ["Hostel & Mess Fee (Approx.)", "Rs. 78,000", "Per Year"],
        ],
    },
    {
        "filename": "scholarships_guide.pdf",
        "title": "Student Scholarships and Financial Assistance Guide (2026-2027)",
        "category": "Scholarship",
        "circular_no": "MCE/SCH/2026/112",
        "date": "November 15, 2026",
        "sections": [
            (
                "1. MCE Merit Scholarship (Institutional)",
                [
                    "Awarded to students who achieve a CGPA of 9.0 and above with no standing arrears and at least 85% attendance.",
                    "Scholarship benefit: 25% waiver on annual tuition fee for CGPA 9.0 to 9.49; 50% waiver on annual tuition fee for CGPA 9.5 and above.",
                    "Merit scholarships are renewed annually based on previous academic year performance.",
                ],
            ),
            (
                "2. First Graduate Scholarship (State Government Scheme)",
                [
                    "Eligible for students who are the first graduate in their family pursuing higher education.",
                    "Annual tuition fee assistance: Rs. 25,000 to Rs. 27,500 per year (subject to government norms).",
                    "Required documents: First Graduate Certificate from Tahsildar, Joint Declaration Form, Community Certificate, Aadhaar Card, and Income Certificate.",
                ],
            ),
            (
                "3. Post-Matric Scholarship (BC / MBC / SC / ST)",
                [
                    "Offered under State and Central Government welfare schemes via the National Scholarship Portal (NSP) and State Scholarship Portal.",
                    "Family annual income threshold: Below Rs. 2,50,000 for SC/ST and as per current government notification for BC/MBC/DNC categories.",
                    "Students must link their Aadhaar-seeded bank account to receive Direct Benefit Transfer (DBT).",
                ],
            ),
            (
                "4. Application Process and Deadlines",
                [
                    "Scholarship Cell opens fresh and renewal applications every year in August. Final submission deadline for 2026-2027 is December 31, 2026.",
                    "Step 1: Complete the online application on the relevant portal (MCE Portal / NSP / State Portal).",
                    "Step 2: Print the submitted form and attach self-attested copies of mark sheets, income certificate, community certificate, bonafide certificate, and bank passbook front page.",
                    "Step 3: Submit the physical dossier to the Scholarship Cell at Administrative Block, Room A-205.",
                    "Note: Submitting an application does not guarantee approval. Final sanction depends on verification by the Scholarship Committee or respective government department.",
                ],
            ),
            (
                "5. Scholarship Cell Contact",
                [
                    "Location: Administrative Block, First Floor, Room A-205.",
                    "Hours: Monday to Friday, 10:00 AM to 4:00 PM.",
                    "Email: scholarships@mce-demo.edu.in | Phone: +91-427-2000-1045.",
                ],
            ),
        ],
    },
    {
        "filename": "placement_cell_guidelines.pdf",
        "title": "Training and Placement Cell Guidelines (2026-2027)",
        "category": "Placement",
        "circular_no": "MCE/TPC/2026/118",
        "date": "December 5, 2026",
        "sections": [
            (
                "1. Placement Eligibility Criteria",
                [
                    "Students in the 7th and 8th semesters of B.Tech programs with a minimum CGPA of 6.5 (company-specific criteria may be higher, often 7.0 or 7.5 CGPA).",
                    "Zero standing arrears is generally required for Tier-1 and Product-based companies. Some service-based recruiters allow up to 2 standing arrears.",
                    "Minimum 80% attendance in Training and Placement (T&P) aptitude, coding, and soft-skills sessions is mandatory to sit for campus drives.",
                ],
            ),
            (
                "2. Registration and One-Student-One-Offer Policy",
                [
                    "Students must register on the MCE Placement Portal and upload an approved single-page resume in PDF format by August 15 of their final year.",
                    "Core / Dream Offer Rule: A student placed in a regular offer (below Rs. 6 LPA) may apply for one Dream Offer (Rs. 6 LPA to Rs. 11.99 LPA).",
                    "Super Dream Offer Rule: Any student may apply for a Super Dream Offer (Rs. 12 LPA and above) regardless of prior offer, subject to TPC coordinator approval.",
                    "Once a student accepts a final offer in the highest eligible category, they are removed from further drives to ensure fair opportunity for peers.",
                ],
            ),
            (
                "3. Drive Day Dress Code and Discipline",
                [
                    "Mandatory formal attire: Light-colored formal shirt, dark trousers, formal shoes, and college ID card (blazers recommended for HR rounds).",
                    "Students must report 30 minutes before the pre-placement talk (PPT). Late entry is strictly disallowed.",
                    "Absentees who registered for a drive without submitting a prior medical/emergency reason 24 hours in advance will be barred from the next 2 placement drives.",
                ],
            ),
            (
                "4. Training Programs & Internships",
                [
                    "Pre-placement training covers Data Structures & Algorithms, Python/Java coding, SQL, Aptitude, Resume Building, and Mock Interviews.",
                    "Final-semester 6-month internships require a No Objection Certificate (NOC) approved by the HOD and Placement Officer before joining.",
                    "Placement Cell Location: Placement Block, 2nd Floor. Email: placements@mce-demo.edu.in | Phone: +91-427-2000-1080.",
                ],
            ),
        ],
    },
    {
        "filename": "hostel_rules_and_facilities.pdf",
        "title": "Hostel Rules, Facilities, and Fee Details (2026-2027)",
        "category": "Hostel",
        "circular_no": "MCE/HST/2026/120",
        "date": "November 20, 2026",
        "sections": [
            (
                "1. Accommodation and Hostel Fees",
                [
                    "Separate on-campus hostels are available for boys (Kaveri Block, Vaigai Block) and girls (Yamuna Block, Cauvery Annexe).",
                    "Room options: 2-sharing (attached washroom), 3-sharing (common washroom), and 4-sharing standard rooms.",
                    "Annual Hostel Room Rent: 4-sharing Rs. 36,000 | 3-sharing Rs. 42,000 | 2-sharing Rs. 54,000.",
                    "Annual Mess Fee (Vegetarian & Non-Vegetarian options): Rs. 42,000 per year (total approx. Rs. 78,000 for 4-sharing with mess).",
                    "Refundable Hostel Caution Deposit: Rs. 10,000 (collected once at the time of hostel admission).",
                ],
            ),
            (
                "2. Hostel Facilities and Timings",
                [
                    "Facilities include high-speed Wi-Fi (6:00 AM to 12:00 AM), 24x7 drinking water (RO), solar hot water, study hall, indoor games room, gym, and laundry service.",
                    "Mess timings: Breakfast 7:30 AM - 8:45 AM | Lunch 12:30 PM - 2:00 PM | Evening Snacks 4:30 PM - 5:30 PM | Dinner 7:30 PM - 9:00 PM.",
                    "Main hostel gate closing time (curfew): 8:30 PM for girls and 9:30 PM for boys. Roll call is taken nightly at 9:30 PM.",
                ],
            ),
            (
                "3. Outpass and Leave Rules",
                [
                    "Students wishing to leave the hostel overnight or on weekends must apply for a digital outpass via the MCE Portal at least 24 hours in advance.",
                    "Outpasses require parent SMS confirmation AND approval by the Hostel Warden. Outpasses are never automatically approved.",
                    "Day outpasses on Sundays and public holidays are valid from 8:00 AM to 7:00 PM.",
                ],
            ),
            (
                "4. Discipline and Prohibited Items",
                [
                    "Ragging in any form is strictly prohibited and punishable under UGC Anti-Ragging Regulations.",
                    "Smoking, alcohol, narcotics, electrical cooking appliances (iron boxes, induction stoves, kettles), and pets are strictly forbidden in hostel rooms.",
                    "Hostel Office Contact: Warden's Office, Kaveri Block Ground Floor. Email: hostel@mce-demo.edu.in | Phone: +91-427-2000-1099.",
                ],
            ),
        ],
    },
    {
        "filename": "college_info_and_circulars.pdf",
        "title": "College Information, Academic Calendar, and General Circulars",
        "category": "General enquiry",
        "circular_no": "MCE/GEN/2026/125",
        "date": "December 15, 2026",
        "sections": [
            (
                "1. About Mahendra College of Engineering (MCE)",
                [
                    "Mahendra College of Engineering (MCE) is the college featured in this CampusMind AI B.Tech AI & Data Science project demonstration.",
                    "Campus Address: Salem - Chennai Highway, Minnampalli, Salem - 636106, Tamil Nadu, India.",
                    "College Working Hours: Monday to Saturday, 8:45 AM to 4:15 PM (Second and Fourth Saturdays are holidays).",
                    "Departments Offered: B.Tech Artificial Intelligence & Data Science (AI&DS), B.E. Computer Science & Engineering (CSE), B.E. Electronics & Communication (ECE), B.Tech Information Technology (IT), and B.E. Mechanical Engineering.",
                ],
            ),
            (
                "2. Central Library and Digital Resources",
                [
                    "Central Library timings: Monday to Friday, 8:00 AM to 7:30 PM; Saturday, 9:00 AM to 4:00 PM.",
                    "UG students can borrow up to 4 books at a time for a period of 14 days. Overdue fine is Rs. 2 per book per day.",
                    "Digital library access includes IEEE Xplore, Springer, NPTEL lecture mirrors, and previous year university question papers.",
                ],
            ),
            (
                "3. Transport and Campus Facilities",
                [
                    "College bus routes cover Tambaram, Velachery, Adyar, Guindy, Porur, and Avadi. Annual bus fee ranges from Rs. 18,000 to Rs. 28,000 depending on distance.",
                    "Medical Room with a qualified nurse is open during college hours near the Main Canteen; emergency ambulance service is available 24x7.",
                ],
            ),
            (
                "4. Latest Academic Circulars (December 2026)",
                [
                    "Circular MCE/GEN/2026/122 (Dec 12, 2026): Pongal Holidays are scheduled from January 14, 2027 to January 17, 2027. Theory examinations commence on January 18, 2027.",
                    "Circular MCE/GEN/2026/124 (Dec 14, 2026): All B.Tech AI & DS final-year students must submit Project Phase-I review slides to their guide by January 5, 2027.",
                    "Circular MCE/GEN/2026/125 (Dec 15, 2026): Anti-ragging helpline numbers are active 24x7 at 1800-180-5522 (National) and +91-427-2000-1000 (Campus).",
                ],
            ),
            (
                "5. General Administration Contacts",
                [
                    "Main Reception: +91-427-2000-1001 | Email: info@mce-demo.edu.in.",
                    "Campus Helpdesk: Mahendra College of Engineering — Use CampusMind AI or raise a Support Ticket.",
                ],
            ),
        ],
    },
]


def build_pdf(doc_data: dict) -> Path:
    output_path = OUTPUT_DIR / doc_data["filename"]
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title=doc_data["title"],
        author="Mahendra College of Engineering (MCE)",
    )

    styles = getSampleStyleSheet()
    header_style = ParagraphStyle(
        "CollegeHeader",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#1E3A8A"),
        spaceAfter=2,
        fontName="Helvetica-Bold",
    )
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontSize=16,
        leading=20,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=4,
        spaceAfter=6,
    )
    meta_style = ParagraphStyle(
        "Meta",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#475569"),
        spaceAfter=10,
    )
    section_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=12,
        leading=15,
        textColor=colors.HexColor("#1D4ED8"),
        spaceBefore=12,
        spaceAfter=5,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=5,
    )

    story = [
        Paragraph("MAHENDRA COLLEGE OF ENGINEERING (MCE)", header_style),
        Paragraph(doc_data["title"], title_style),
        Paragraph(
            f"<b>Category:</b> {doc_data['category']} &nbsp;|&nbsp; "
            f"<b>Circular No:</b> {doc_data['circular_no']} &nbsp;|&nbsp; "
            f"<b>Date:</b> {doc_data['date']}",
            meta_style,
        ),
        HRFlowable(width="100%", thickness=1, color=colors.HexColor("#2563EB"), spaceAfter=10),
    ]

    for heading, paragraphs in doc_data["sections"]:
        story.append(Paragraph(heading, section_style))
        for text in paragraphs:
            story.append(Paragraph(f"&bull; {text}", body_style))

    if "table" in doc_data:
        story.append(Spacer(1, 10))
        story.append(Paragraph("Quick Reference Summary", section_style))
        tbl = Table(doc_data["table"], repeatRows=1, colWidths=[5.5 * cm, 5.5 * cm, 6 * cm])
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1D4ED8")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                    ("PADDING", (0, 0), (-1, -1), 7),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EFF6FF")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ]
            )
        )
        story.append(tbl)

    story.append(Spacer(1, 18))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#CBD5E1"), spaceAfter=6))
    story.append(
        Paragraph(
            "<i>Disclaimer: This is a sample demonstration document prepared for Mahendra College of Engineering (MCE) "
            "as part of the CampusMind AI B.Tech AI &amp; Data Science project. No real student personal data is contained herein. "
            "Official requests require college authority approval.</i>",
            meta_style,
        )
    )

    doc.build(story)
    return output_path


def main() -> None:
    print(f"Generating {len(DOCUMENTS)} sample college PDFs in {OUTPUT_DIR}...")
    for item in DOCUMENTS:
        path = build_pdf(item)
        print(f"  [OK] {path.name} ({path.stat().st_size:,} bytes)")
    print("Done.")


if __name__ == "__main__":
    main()
