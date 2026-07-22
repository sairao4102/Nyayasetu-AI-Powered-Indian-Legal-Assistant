const mongoose = require('mongoose');

const lawSchema = new mongoose.Schema({
    title: {
        type: String,
        required: true
    },
    description: {
        type: String,
        required: true
    },
    dateEnacted: {
        type: Date,
        required: true
    },
    sections: [{
        sectionNumber: {
            type: String,
            required: true
        },
        sectionText: {
            type: String,
            required: true
        }
    }]
});

const Law = mongoose.model('Law', lawSchema);

module.exports = Law;