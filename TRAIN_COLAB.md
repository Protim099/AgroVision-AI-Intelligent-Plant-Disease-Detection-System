# Google Colab e model training
1. Runtime > Change runtime type > GPU.
2. Project folder (`data/` soho) zip kore Google Drive e `project.zip` name e upload korun.
3. Cell e run korun:

        from google.colab import drive; drive.mount('/content/drive')
        !unzip -q /content/drive/MyDrive/project.zip -d /content/p
        %cd /content/p/agrovision-ai
        !python -m ai_model.train --data data
        !python -m ai_model.evaluate
        !cp -r models /content/drive/MyDrive/agrovision_models

4. `agrovision_models` er file gulo apnar PC er `models/` folder e rakhun.
Colab ar PC te TensorFlow version same rakhben.
