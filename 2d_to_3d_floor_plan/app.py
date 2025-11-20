import streamlit as st
import os
from PIL import Image
import tempfile
from generator import House3DGenerator
from config import ENHANCED_PROMPT

# Page configuration
st.set_page_config(
    page_title="3D House Generator",
    page_icon="🏠",
    layout="wide"
)

def main():
    st.title("🏠 Enhanced 3D House Generator")
    st.markdown("Convert 2D floor plans into stunning 3D photorealistic renders.")

    # Sidebar for configuration
    with st.sidebar:
        st.header("Configuration")
        st.info("Using default generation parameters for optimal results.")
        
        # Advanced settings (collapsible)
        with st.expander("Advanced Settings"):
            custom_prompt = st.text_area(
                "Custom Prompt (Optional)", 
                value="",
                help="Override the default architectural prompt."
            )
            
    # Main content area
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("1. Upload Floor Plan")
        uploaded_file = st.file_uploader("Choose a floor plan image", type=['png', 'jpg', 'jpeg'])
        
        if uploaded_file is not None:
            # Display uploaded image
            image = Image.open(uploaded_file)
            st.image(image, caption="Uploaded Floor Plan", use_container_width=True)
            
            # Log container
            st.subheader("Generation Logs")
            log_container = st.empty()
            logs = []

            def status_callback(message: str):
                logs.append(message)
                # Join logs with newlines and display in a code block
                log_container.code("\n".join(logs))

            # Generate button
            if st.button("Generate 3D Render", type="primary", use_container_width=True):
                with st.spinner("Generating 3D render... This may take a minute."):
                    # Create a temporary file for the uploaded image
                    with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp_file:
                        uploaded_file.seek(0)
                        tmp_file.write(uploaded_file.read())
                        tmp_path = tmp_file.name
                    
                    try:
                        # Initialize generator
                        generator = House3DGenerator()
                        
                        # Generate
                        result = generator.generate_from_floorplan(
                            tmp_path, 
                            custom_prompt=custom_prompt if custom_prompt else None,
                            status_callback=status_callback
                        )
                        
                        if result:
                            # Extract result URL
                            images = result.get("images", [])
                            if images:
                                image_url = images[0].get("url")
                                st.session_state.generated_image_url = image_url
                                st.success("Generation successful!")
                            else:
                                st.error("No images returned from the API.")
                        else:
                            st.error("Generation failed. Please check the logs.")
                            
                    except Exception as e:
                        st.error(f"An error occurred: {str(e)}")
                    finally:
                        # Cleanup temp file
                        if os.path.exists(tmp_path):
                            os.remove(tmp_path)

    with col2:
        st.subheader("2. 3D Result")
        if 'generated_image_url' in st.session_state:
            st.image(
                st.session_state.generated_image_url, 
                caption="Generated 3D Render", 
                use_container_width=True
            )
            
            # Download button
            st.markdown(f"[Download Image]({st.session_state.generated_image_url})")
        else:
            st.info("Upload a floor plan and click 'Generate' to see the result here.")

if __name__ == "__main__":
    main()
