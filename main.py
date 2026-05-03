from fastapi import FastAPI, Path, HTTPException, Query
from pydantic import BaseModel, computed_field, Field
from typing import List, Literal, Annotated, Optional
from fastapi.responses import JSONResponse
import json


app = FastAPI()


class Patient(BaseModel):

    id: Annotated[str, Field(..., description='ID of the patient', examples=['P001'])]
    name: Annotated[str, Field(..., description='Name of the patient')]
    city: Annotated[str, Field(..., description='City where the patient is living')]
    age: Annotated[int, Field(..., gt=0, lt=120, description='Age of the patient')]
    gender: Annotated[Literal['male', 'female', 'others'], Field(..., description='Gender of the patient')]
    height: Annotated[float, Field(..., gt=0, description='Height of the patient in mtrs')]
    weight: Annotated[float, Field(..., gt=0, description='Weight of the patient in kgs')]

    @computed_field
    @property
    def bmi(self) -> float:
        bmi = round(self.weight/(self.height**2),2)
        return bmi
    
    @computed_field
    @property
    def verdict(self) -> str:

        if self.bmi < 18.5:
            return 'Underweight'
        elif self.bmi < 25:
            return 'Normal'
        elif self.bmi < 30:
            return 'Normal'
        else:
            return 'Obese'



# ------- update ----------- 
class PatientUpdate(BaseModel):
    name: Annotated[Optional[str], Field(default=None)]
    city: Annotated[Optional[str], Field(default=None)]
    age: Annotated[Optional[int], Field(default=None, gt=0)]
    gender: Annotated[Optional[Literal['male', 'female']], Field(default=None)]
    height: Annotated[Optional[float], Field(default=None, gt=0)]
    weight: Annotated[Optional[float], Field(default=None, gt=0)]

# ---- update end -------


def load_data():
    with open("patients.json", "r") as file:
        data = json.load(file)
    return data

def save_data(data):
    with open("patients.json", "w") as file:
        json.dump(data, file)


@app.get("/")
def hello():
    return {"message": "Patient management system API by neeraj."}

@app.get("/about")
def about():
    return {"message": "This is the about page of Patient management system API."}


@app.get("/patients")
def get_patients():
    data = load_data()
    return data

@app.get("/patients/{patient_id}")
def view_patient(patient_id: str = Path(..., description="The ID of the patient to retrieve", example="P001")):
    data = load_data()
    if patient_id.upper() in data:
        return data[patient_id.upper()]
    raise HTTPException(status_code=404, detail="Patient not found")

    
@app.get("/sort")
def sort_patients(sort_by: str = Query(..., description="Field to be sorted by height, weight or bmi"), order: str = Query("asc", description="Sort order: asc or desc")):
    valid_sort_fields = {"height", "weight", "bmi"}
    if sort_by.lower() not in valid_sort_fields:
        raise HTTPException(status_code=400, detail=f"Invalid sort field. Must be one of {valid_sort_fields}")
    if order.lower() not in ["asc", "desc"]:
        raise HTTPException(status_code=400, detail='Invalid sort order. Must be "asc" or "desc"')
    
    data = load_data()
    sorted_data = sorted(data.values(), key=lambda x: x.get(sort_by.lower(), 0), reverse=(order.lower() == "desc"))
    return sorted_data

# sort?sort_by=height&order=desc
     
    
@app.post('/create')

def create_patient(patient: Patient):

    # load existing data
    data = load_data()

    # check if the patient already exists
    if patient.id in data:
        raise HTTPException(status_code=400, detail='Patient already exists')

    # new patient add to the database
    data[patient.id] = patient.model_dump(exclude=['id'])

    # save into the json file
    save_data(data)

    return JSONResponse(status_code=201, content={'message':'patient created successfully'})


# update patient
@app.put('/update/{patient_id}')
def update_patient(patient_id: str = Path(..., description="The ID of the patient to update", example="P001"), patient_update: PatientUpdate = ...):

    # load existing data
    data = load_data()

    # check if the patient exists
    if patient_id.upper() not in data:
        raise HTTPException(status_code=404, detail='Patient not found')

    # update the patient details
    existing_patient_data = data[patient_id.upper()]
    update_data = patient_update.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        if value is not None:
            existing_patient_data[key] = value

    # Recalculate BMI and verdict if height or weight is updated
    if 'height' in update_data or 'weight' in update_data:
        height = existing_patient_data.get('height')
        weight = existing_patient_data.get('weight')
        if height and weight:
            bmi = round(weight / (height ** 2), 2)
            existing_patient_data['bmi'] = bmi
            if bmi < 18.5:
                existing_patient_data['verdict'] = 'Underweight'
            elif bmi < 25:
                existing_patient_data['verdict'] = 'Normal'
            elif bmi < 30:
                existing_patient_data['verdict'] = 'Overweight'
            else:
                existing_patient_data['verdict'] = 'Obese'

    # save into the json file
    save_data(data)

    return JsonResponse(status_code=200, content={'message':'Patient updated successfully'})

    # delete patient
@app.delete('/delete/{patient_id}')
def delete_patient(patient_id: str = Path(..., description="The ID of the patient to delete", example="P001")):

    # load existing data
    data = load_data()

    # check if the patient exists
    if patient_id.upper() not in data:
        raise HTTPException(status_code=404, detail='Patient not found')

    # delete the patient
    del data[patient_id.upper()]

    # save into the json file
    save_data(data)

    return JSONResponse(status_code=200, content={'message':'Patient deleted successfully'})    