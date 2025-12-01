from .interface import create_interface


demo = create_interface()

if __name__ == "__main__":
    demo.launch(
        server_name="0.0.0.0",
        server_port=8006,
        share=True,
        debug=True,
        prevent_thread_lock=True,
    )
