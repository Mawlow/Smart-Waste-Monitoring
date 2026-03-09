"""WTForms for the application."""
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, IntegerField, FloatField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, NumberRange, ValidationError

from app.models import User, TrashBin


class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(min=2, max=80)])
    password = PasswordField("Password", validators=[DataRequired()])
    remember_me = BooleanField("Remember Me", default=False)


class RegisterForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(min=2, max=80)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField("Confirm Password", validators=[DataRequired(), EqualTo("password")])

    def validate_username(self, field):
        if User.query.filter_by(username=field.data).first():
            raise ValidationError("Username already taken.")

    def validate_email(self, field):
        if User.query.filter_by(email=field.data.lower()).first():
            raise ValidationError("Email already registered.")


class TrashBinForm(FlaskForm):
    name = StringField("Trash Bin Name", validators=[DataRequired(), Length(max=100)])
    location = StringField("Location Description", validators=[DataRequired(), Length(max=200)])
    esp32_ip = StringField("ESP32 IP Address", validators=[DataRequired(), Length(max=45)])
    latitude = FloatField("Latitude", validators=[Optional(), NumberRange(-90, 90)])
    longitude = FloatField("Longitude", validators=[Optional(), NumberRange(-180, 180)])

    def validate_esp32_ip_unique(self, bin_id=None):
        q = TrashBin.query.filter_by(esp32_ip=self.esp32_ip.data.strip())
        if bin_id is not None:
            q = q.filter(TrashBin.id != bin_id)
        if q.first():
            raise ValidationError("A bin with this ESP32 IP already exists.")
