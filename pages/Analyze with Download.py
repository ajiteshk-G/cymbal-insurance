import streamlit as st
from PIL import Image
import re
import json
from google import genai
from google.genai import types
from google.cloud import storage

def format_markdown_json(json_string):
    response_text = re.sub(r"json", "", json_string)
    response_text = re.sub(r"```", "", response_text)
    try:
        json_response = json.loads(response_text)
        return json_response
    except json.JSONDecodeError as e:
        st.error(f"Error parsing JSON: {e}")
        return None

client = genai.Client(
    vertexai=True,
    project="mb-poc-352009",
    location="us-central1"
)

def generate_analysis(doc_analysed):
    document1 = types.Part.from_uri(
        file_uri=doc_analysed,
        mime_type="application/pdf",
    )
    text1 = types.Part.from_text(text="""SYSTEM: ```You are an expert in Motor Insurance Analysis. Your task is to meticulously analyze provided policy document.  Your analysis should be based solely on the provided documentation. You are to output the final analysis and recommendation in a JSON format.```
INSTRUCTION: ```Carefully review all the provided policy document. Your analysis must include, but is not limited to, the following aspects. Make, Model, Registration No, RTO, Chassis No., Cubic Capacity /Watts, Seats, Year of Manufacture, Body Type, Engine No., End of the Insurance Policy

{
    "analysis": {
        "Make": "Example Make",
        "Model": "Example Model",
        "Registration No": "Example Registration",
        "IDV": "Example Insurance Declared Value in INR",
        "Basic Own Damage Premium": "Value in INR",
        "Liability Premium": "Value in INR",
        "No Claim Bonus": "Value in Percentage, Add % sign after the number",
        "Add on Coverages": "Names of Add on Coverages in an Array Format",
        "RTO": "Example RTO",
        "Chassis No": "Example Chassis",
        "Cubic Capacity/Watts": "Example Capacity",
        "Seats": "Example Seats",
        "Year of Manufacture": "Example Year",
        "Body Type": "Example Body Type",
        "Engine No": "Example Engine No",
        "End Date of the Insurance Policy": "Date in DD/MM/YYYY Format"
    }
}
```""")

    model = "gemini-2.0-flash-exp"
    contents = [
        types.Content(
            role="user",
            parts=[
                document1,
                text1
            ]
        )
    ]
    generate_content_config = types.GenerateContentConfig(
        temperature=1,
        top_p=0.95,
        max_output_tokens=8192,
        response_modalities=["TEXT"],
        safety_settings=[types.SafetySetting(
            category="HARM_CATEGORY_HATE_SPEECH",
            threshold="OFF"
        ), types.SafetySetting(
            category="HARM_CATEGORY_DANGEROUS_CONTENT",
            threshold="OFF"
        ), types.SafetySetting(
            category="HARM_CATEGORY_SEXUALLY_EXPLICIT",
            threshold="OFF"
        ), types.SafetySetting(
            category="HARM_CATEGORY_HARASSMENT",
            threshold="OFF"
        )],
    )

    try:
        response = client.models.generate_content(
            model=model,
            contents=contents,
            config=generate_content_config,
        )
        return response.text
    except Exception as e:
        st.error(f"Error generating analysis: {e}")
        return None

# Generate Recommendation Function
def genai_recommendations(doc_analysed, addon_cover_doc):
    document1 = types.Part.from_uri(
        file_uri=doc_analysed,
        mime_type="application/pdf",
    )
    document2 = types.Part.from_uri(
        file_uri=addon_cover_doc,
        mime_type="application/pdf",
    )
    text1 = types.Part.from_text(text="""SYSTEM: ``` Analyze the provided car insurance policy and the Cymbal Motor Add-ons document. 
    Extract the existing add-on covers and No Claim Bonus (NCB) from the policy.
    Then, as a motor insurance expert, recommend suitable Cymbal add-on covers tailored to the vehicle type (4-wheeler, 2-wheeler, or EV). Total use max 200 words.
    Format: Summary of existing policy (insurer, type, add-ons, NCB) followed by bulleted Cymbal add-on recommendations with brief coverage benefit descriptions.```
    ```""")

    model = "gemini-2.0-flash-exp"
    contents = [
        types.Content(
            role="user",
            parts=[
                document1,
                text1
            ]
        )
    ]
    generate_content_config = types.GenerateContentConfig(
        temperature=1,
        top_p=0.95,
        max_output_tokens=8192,
        response_modalities=["TEXT"],
        safety_settings=[types.SafetySetting(
            category="HARM_CATEGORY_HATE_SPEECH",
            threshold="OFF"
        ), types.SafetySetting(
            category="HARM_CATEGORY_DANGEROUS_CONTENT",
            threshold="OFF"
        ), types.SafetySetting(
            category="HARM_CATEGORY_SEXUALLY_EXPLICIT",
            threshold="OFF"
        ), types.SafetySetting(
            category="HARM_CATEGORY_HARASSMENT",
            threshold="OFF"
        )],
    )

    try:
        response = client.models.generate_content(
            model=model,
            contents=contents,
            config=generate_content_config,
        )
        return response.text
    except Exception as e:
        st.error(f"Error generating analysis: {e}")
        return None

def display_json(json_data):
    st.write("## Analysis Report")
    if json_data:
        try:
            if isinstance(json_data, dict) and "analysis" in json_data:
                analysis = json_data["analysis"]
                for key, value in analysis.items():
                    st.subheader(f"***{key.replace('_', ' ').title()}***", divider="gray")
                    if isinstance(value, (dict, list)):
                        st.json(value)
                    else:
                        st.write(f"- {value}")
            else:
                st.write("Invalid JSON format. 'analysis' key not found.")
        except Exception as e:
            st.error(f"Error displaying JSON: {e}")

def creds_entered():
    if st.session_state["user"].strip() == "cymbal" and st.session_state["passwd"].strip() == "123":
        st.session_state["authenticated"] = True
    else:
        st.session_state["authenticated"] = False
        if not st.session_state["passwd"]:
            st.warning("Please enter password.")
        elif not st.session_state["user"]:
            st.warning("Please enter username.")
        else:
            st.error("Invalid Username/Password.")

# def authenticate_user():
#     if "authenticated" not in st.session_state:
#         st.text_input(label="Username:", value="", key="user", on_change=creds_entered)
#         st.text_input(label="Password", value="", key="passwd", type="password", on_change=creds_entered)
#         return False
#     else:
#         if st.session_state["authenticated"]:
#             return True
#         else:
#             st.text_input(label="Username:", value="", key="user", on_change=creds_entered)
#             st.text_input(label="Password:", value="", key="passwd", type="password", on_change=creds_entered)
#             return False

def upload_to_gcs(uploaded_file, bucket_name, destination_blob_name):
    """Uploads a file to the Google Cloud Storage bucket."""
    storage_client = storage.Client()
    bucket = storage_client.bucket(bucket_name)
    blob = bucket.blob(destination_blob_name)
    try:
        blob.upload_from_file(uploaded_file)
        st.success(f"File '{uploaded_file.name}' uploaded to GCS successfully!")
    except Exception as e:
        st.error(f"Error uploading file: {e}")

def download_file_from_gcs(bucket_name, source_blob_name, destination_file_name):
    storage_client = storage.Client()
    bucket = storage_client.bucket(bucket_name)
    blob = bucket.blob(source_blob_name)
    try:
        file_bytes = blob.download_as_bytes()
        st.download_button(
            label="Download PDF",
            data=file_bytes,
            file_name=destination_file_name,
            mime="application/pdf",
        )
    except Exception as e:
        st.error(f"Error downloading file: {e}")

def main():
    #if authenticate_user():
        st.markdown("<h2 style='color: red;'>Competitor Policy Analysis</h2>", unsafe_allow_html=True)

        logo_image = Image.open("images/cymbal-logo.png")
        st.sidebar.image(logo_image, width=200)

        # Recommendation section added to the sidebar
        st.sidebar.write("""                     """)
        st.sidebar.subheader("Join the Cymbal trusted by over 3 Crore+ Happy Customers")
        # st.sidebar.write("""Unlock the secrets hidden within your car insurance policy""")

        # Add Car Image
        car_image = Image.open("images/magic_car.png")  
        st.sidebar.image(car_image, width=250) # Adjust width as needed 

        # Recommendation section added to the sidebar
        st.sidebar.subheader("Recommendations")
        ergo_addon_offerings="gs://hdfc-ergo-motor-claim-analysis-1/Cymbal_Motor_Addons.pdf"

        document_options = {
            "My-Car-Policy": "gs://hdfc-ergo-motor-claim-analysis-1/your_car_policy.pdf",
            "Sample-Acko-Policy-i20": "gs://hdfc-ergo-motor-claim-analysis-1/i20.pdf",
            "Sample-NIA-Policy-HondaCity": "gs://hdfc-ergo-motor-claim-analysis-1/hondacity.pdf",
            "Sample-Ergo-Policy-xuv700": "gs://hdfc-ergo-motor-claim-analysis-1/xuv700.pdf",
            "Sample-Ergo-Policy-i10": "gs://hdfc-ergo-motor-claim-analysis-1/i10.pdf",
        }

        uploaded_file = st.file_uploader("Upload Your Policy", type=["pdf"])

        selected_document = st.selectbox("Select Your Policy or Sample Policy", list(document_options.keys()))
        doc_uri = document_options[selected_document]
        bucket_name = "hdfc-ergo-motor-claim-analysis-1"
        source_blob_name = doc_uri.replace("gs://hdfc-ergo-motor-claim-analysis-1/", "")
        destination_file_name = source_blob_name

        col1, col2, col3 = st.columns(3)

        if col1.button("Upload Your Policy") and uploaded_file is not None:
            upload_to_gcs(uploaded_file, bucket_name, "your_car_policy.pdf")

        if col2.button("Analyze Policy"):
            analysis_result = generate_analysis(doc_uri)
            if analysis_result:
                content_compliance_json = format_markdown_json(analysis_result)
                display_json(content_compliance_json)
                st.sidebar.write(genai_recommendations(doc_uri, ergo_addon_offerings))

        if col3.button("Download Policy"):
            download_file_from_gcs(bucket_name, source_blob_name, destination_file_name)

if __name__ == "__main__":
    main()
