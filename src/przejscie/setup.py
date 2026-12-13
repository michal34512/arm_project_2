from setuptools import setup

setup(
    name='przejscie', version='0.1.0', packages=['przejscie'],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/przejscie']),
        ('share/przejscie', ['package.xml']),
    ],
    entry_points={'console_scripts': ['jedz = przejscie.robot:main']},
)
