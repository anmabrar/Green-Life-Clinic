# Class diagram (Mermaid source)

The picture is in `class_diagram.png`. Paste this into https://mermaid.live to edit it.

```mermaid
classDiagram
    class Department {
        +int id
        +str name
        +int floor
        +slug()
    }
    class Doctor {
        +int id
        +str name
        +Department department
        +str specialization
        +date joining_date
        +Decimal consultation_fee
        +bool is_available
    }
    class User {
        +int id
        +str username
        +str email
        +bool is_active
        +bool is_staff
    }
    class Token {
        +str key
        +User user
    }
    class PatientProfile {
        +int id
        +User user
        +str phone
        +str address
    }
    class AppointmentRequest {
        +int id
        +User patient
        +Doctor doctor
        +date appointment_date
        +str problem
        +str status
        +datetime created_at
    }
    Department "1" --> "*" Doctor
    Doctor "1" --> "*" AppointmentRequest
    User "1" --> "*" AppointmentRequest
    User "1" --> "1" PatientProfile
    User "1" --> "1" Token
```
